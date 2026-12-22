"""clipengine command line.

    uv run clipengine watch                  new VODs, uploads, viewer clips (last 7 days)
    uv run clipengine list                   what the database holds per streamer
    uv run clipengine suggest --since 48h    top streamers by English GTA VI clip views
    uv run clipengine approve LOGIN          owner said yes: add to the register
    uv run clipengine reject LOGIN           owner said no: never suggest again
    uv run clipengine fetch --dry-run        plan the most-viewed stretches of finished VODs
    uv run clipengine fetch                  ... and download only those, via yt-dlp
    uv run --extra gpu clipengine analyze    transcripts, F1 cuts, review packages
    uv run clipengine judge ID --file F      store the verdict on review package ID
    uv run --extra publish clipengine publish m23-f1 [--go]
                                             next free fixed slot on YouTube + TikTok folder
"""

from __future__ import annotations

import argparse
import re
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx

from . import config, db, register, suggest as suggest_mod, watch as watch_mod
from . import fetch as fetch_mod
from .twitch import TokenStore, Twitch, TwitchError


class UsageError(Exception):
    pass


def parse_when(text: str, *, now: datetime) -> datetime:
    """'48h', '7d', '2026-11-19' or a full ISO timestamp (UTC when no offset)."""
    match = re.fullmatch(r"(\d+(?:\.\d+)?)([hd])", text.strip())
    if match:
        amount = float(match.group(1))
        return now - (timedelta(hours=amount) if match.group(2) == "h" else timedelta(days=amount))
    try:
        moment = datetime.fromisoformat(text.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise UsageError(f"cannot read time '{text}': use 48h, 7d or 2026-11-19T00:00Z") from exc
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def open_db() -> sqlite3.Connection:
    return db.connect(config.db_path())


def make_twitch(con: sqlite3.Connection) -> Twitch:
    secrets = config.load_secrets()
    if len(secrets) < 2:
        raise UsageError(
            "Twitch credentials missing: TWITCH_CLIENT_ID and TWITCH_CLIENT_SECRET belong in "
            "workspace/projects/gta6-clipping/context/.env of the primary checkout"
        )
    store = TokenStore(lambda: db.meta_get(con, "twitch_app_token"),
                       lambda value: db.meta_set(con, "twitch_app_token", value))
    return Twitch(secrets["TWITCH_CLIENT_ID"], secrets["TWITCH_CLIENT_SECRET"], token_store=store)


def load_and_sync(con: sqlite3.Connection) -> list[register.Streamer]:
    streamers = register.load(config.register_path())
    register.sync(con, streamers)
    return streamers


# --- commands ---------------------------------------------------------------

def cmd_watch(args, con, *, twitch=None, http=None) -> int:
    streamers = load_and_sync(con)
    if not streamers:
        print("register is empty: nothing to watch (see config/streamers.yaml)")
        return 0
    twitch = twitch or make_twitch(con)
    http = http or httpx.Client(timeout=30)
    results = watch_mod.watch(con, twitch, http, days=args.days, max_pages=args.max_pages,
                              chunk_hours=args.chunk_hours,
                              only=[x.lower() for x in args.only] if args.only else None)
    print(f"{'streamer':<24}{'VODs':>6}{'new':>5}{'clips':>7}{'new':>5}{'YT':>4}{'new':>5}")
    failed = 0
    for r in results:
        print(f"{r.login:<24}{r.vods:>6}{r.new_vods:>5}{r.clips:>7}{r.new_clips:>5}"
              f"{r.uploads:>4}{r.new_uploads:>5}")
        for err in r.errors:
            failed += 1
            print(f"  ! {err}")
    print(f"Twitch calls: {twitch.calls}")
    return 1 if failed else 0


def cmd_list(args, con) -> int:
    load_and_sync(con)
    since = db.iso(datetime.now(timezone.utc) - timedelta(days=args.days))
    logins = [args.streamer.lower()] if args.streamer else [
        r["login"] for r in con.execute(
            "SELECT login FROM streamers WHERE active = 1 ORDER BY priority, login")]
    for login in logins:
        print(f"== {login}")
        # Same rule as watch: a VOD shows when any part of it lies in the window.
        videos = con.execute(
            "SELECT * FROM videos WHERE streamer = ? AND "
            "datetime(created_at, '+' || COALESCE(duration_s, 0) || ' seconds') >= datetime(?) "
            "ORDER BY created_at DESC", (login, since)).fetchall()
        for v in videos:
            dur = f"{v['duration_s'] // 60}m" if v["duration_s"] else "?"
            muted = " muted" if v["muted_segments"] else ""
            print(f"  {v['source']:<7} {v['ext_id']:<14} {v['created_at']} {dur:>6}{muted} "
                  f"[{v['status']}] {(v['title'] or '')[:50]}")
        clips = con.execute(
            "SELECT * FROM crowd_clips WHERE streamer = ? AND created_at >= ? "
            "ORDER BY view_count DESC LIMIT ?", (login, since, args.limit)).fetchall()
        total = con.execute(
            "SELECT COUNT(*) FROM crowd_clips WHERE streamer = ? AND created_at >= ?",
            (login, since)).fetchone()[0]
        print(f"  clips: {total} in window, top {len(clips)} by views")
        for c in clips:
            gta = "GTA6" if c["game_id"] == config.GTA6_GAME_ID else (c["game_id"] or "?")
            print(f"    {c['view_count']:>7} views {c['duration_s']:>5.1f}s "
                  f"vod {c['video_id'] or '-'}@{c['vod_offset'] if c['vod_offset'] is not None else '-'}"
                  f" {gta:<10} {c['created_at']} {(c['title'] or '')[:40]}")
    return 0


def cmd_suggest(args, con, *, twitch=None, now: datetime | None = None) -> int:
    load_and_sync(con)
    now = now or datetime.now(timezone.utc)
    start = parse_when(args.since, now=now)
    end = parse_when(args.until, now=now) if args.until else now
    if start >= end:
        raise UsageError("--since must be before --until")
    twitch = twitch or make_twitch(con)
    picked = suggest_mod.suggest(con, twitch, game_id=config.GTA6_GAME_ID, start=start, end=end,
                                 chunk_hours=args.chunk_hours, max_pages=args.max_pages,
                                 lang=args.lang, top=args.top)
    report = suggest_mod.render_report(picked, start=start, end=end, lang=args.lang)
    print(report)
    if not args.no_report:
        path = config.reports_dir() / f"suggest-{now.strftime('%Y%m%d-%H%M')}.md"
        path.write_text(report, encoding="utf-8")
        print(f"report: {path}")
    print(f"Twitch calls: {twitch.calls}")
    return 0


def cmd_approve(args, con, *, twitch=None) -> int:
    path = config.register_path()
    load_and_sync(con)
    for raw in args.logins:
        login = raw.lower()
        row = con.execute("SELECT * FROM suggestions WHERE login = ?", (login,)).fetchone()
        name, language = (row["display_name"], row["language"]) if row else (None, args.language)
        if name is None:
            twitch = twitch or make_twitch(con)
            users = twitch.users(logins=[login])
            if not users:
                raise UsageError(f"Twitch login '{login}' not found")
            name = users[0]["display_name"]
        register.append(path, register.Streamer(
            name=name, twitch=login, language=language, youtube=args.youtube,
            layout=args.layout, priority=args.priority))
        if row:
            with con:
                con.execute("UPDATE suggestions SET status = 'approved', updated_at = ? "
                            "WHERE login = ?", (db.utcnow(), login))
        print(f"added {name} ({login}) to {path}")
    load_and_sync(con)
    return 0


def hms(seconds: float) -> str:
    s = int(seconds)
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}"


def cmd_fetch(args, con, *, twitch=None, downloader=None, probe=None) -> int:
    load_and_sync(con)
    twitch = twitch or make_twitch(con)
    results = fetch_mod.fetch(
        con, twitch, downloader=downloader or fetch_mod.YtDlp(), probe=probe or fetch_mod.ffprobe,
        streamers=[x.lower() for x in args.streamer] if args.streamer else None,
        video_ids=args.video, days=args.days, top=args.top, min_views=args.min_views,
        pad=args.pad, max_len=args.max_len, dry_run=args.dry_run)
    failed = 0
    for res in results:
        muted = f", {res.muted_skipped} muted skipped" if res.muted_skipped else ""
        print(f"== {res.streamer} {res.source}{muted}{': ' + res.note if res.note else ''}")
        for s in res.sections:
            where = (f"{hms(s['win_start_s'])}-{hms(s['win_end_s'])}" if s["kind"] == "vod"
                     else f"clip {s['top_clip_id'][:28]}")
            state = s["status"] if s["status"] != "fetched" else (
                f"{s['file']} {s['file_duration_s']:.1f}s {s['width']}x{s['height']}")
            if s["status"] == "failed":
                failed += 1
                state += f" ({s['last_error']})"
            print(f"  #{s['rank'] or '-'} {where:<20} {s['views']:>8} views "
                  f"{s['clips']:>3} clips  {state}")
    if args.dry_run:
        print("dry run: nothing downloaded")
    return 1 if failed else 0


def cmd_analyze(args, con, *, transcriber=None, stills=None) -> int:
    from . import analyze as analyze_mod  # keeps faster-whisper out of the other commands

    results = analyze_mod.analyze(
        con, data_dir=config.data_dir(), transcriber=transcriber or analyze_mod.whisper_transcriber,
        stills=stills or analyze_mod.extract_stills, section_ids=args.section, redo=args.redo,
        target_s=args.length)
    for r in results:
        s = r.section
        text = " ".join(w["w"] for w in r.transcript.words if r.in_s <= w["s"] <= r.out_s)
        print(f"moment {r.moment_id}: {s['streamer']} {s['views']} views, "
              f"{r.in_s:.1f}-{r.out_s:.1f}s ({r.out_s - r.in_s:.1f}s), "
              f"whisper {r.transcript.run_s}s for {r.transcript.audio_s}s audio")
        print(f"  package {r.package}")
        print(f"  \"{text[:160]}{'...' if len(text) > 160 else ''}\"")
    if not results:
        print("nothing to analyze: every fetched section has a moment (use --redo)")
    return 0


def cmd_judge(args, con) -> int:
    import json

    from . import analyze as analyze_mod

    try:
        answer = json.loads(Path(args.file).read_text(encoding="utf-8"))
        row = analyze_mod.judge(con, args.moment, answer)
    except (OSError, ValueError, analyze_mod.AnalyzeError) as exc:
        raise UsageError(f"judge {args.moment}: {exc}") from exc
    print(f"moment {row['id']}: {row['status']} ({row['category'] or '-'}) {row['title'] or ''}")
    return 0


def _span(text: str) -> tuple[float, float]:
    a, _, b = text.partition("-")
    try:
        span = float(a), float(b)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r}: want FROM-TO in seconds, e.g. 25-55.9")
    if span[0] >= span[1]:
        raise argparse.ArgumentTypeError(f"{text!r}: FROM must lie before TO")
    return span


def _main_at(text: str) -> list[float]:
    when, _, where = text.partition("=")
    return [*_span(when), *_span(where)]


def cmd_render(args, con, *, renderer=None, measurer=None, listener=None, planner=None) -> int:
    from . import produce

    if listener is None and not args.no_caption_check:
        from . import analyze as analyze_mod

        def listener(video):  # hear the rendered audio again, independent of the cut list
            lang = "en"
            return analyze_mod.whisper_transcriber()(video, lang).words

    try:
        edl, video, result = produce.produce(
            con, args.moment, data_dir=config.data_dir(),
            layouts=produce.load_layouts(config.ENGINE_DIR / "config" / "layouts.yaml"),
            style=args.style, renderer=renderer or produce.render_mod.render,
            measurer=measurer or produce.measure, listener=listener, planner=planner,
            accept_band=args.accept_band, accept_edge=args.accept_edge,
            caption_off=args.caption_off, main_at=args.main_at)
    except (produce.ProduceError, produce.render_mod.RenderError,
            produce.follow.FollowError) as exc:
        raise UsageError(str(exc)) from exc
    m = result.measured
    print(f"{edl['id']}: {edl['title']}")
    print(f"  {m['width']}x{m['height']} {m['fps']} fps, {m['duration']:.2f} s, {m['lufs']} LUFS, "
          f"captions drift {m.get('caption_drift_s')} s, style {edl['style']}")
    print(f"  hooks: {' | '.join(edl['hooks'])}")
    plan = edl["follow"]
    seen = sum(1 for b in plan["boxes"] if b)
    print(f"  gameplay window {plan['crop_w']}x{plan['crop_h']} follows the main object: "
          f"seen in {seen}/{len(plan['boxes'])} samples, x {min(plan['x'])}-{max(plan['x'])}")
    if m.get("object_wider_s"):
        print(f"  note: main object wider than the window at {len(m['object_wider_s'])} "
              f"samples, band kept filled (owner 2026-11-19)")
    if m.get("band_accepted"):
        print(f"  note: {len(m['band_stretches'])} band stretch(es) accepted: "
              f"{m['band_accepted']}")
    print(f"  {'READY' if result.passed else 'FAILED'}: {video}")
    for failure in result.failures:
        print(f"  ! {failure}")
    return 0 if result.passed else 1


def cmd_publish(args, con, *, youtube=None, now: datetime | None = None) -> int:
    from . import publish as pub

    data = config.data_dir()
    now = now or pub.now_utc()
    try:
        added = pub.import_ledger(con, data / "publish" / "youtube.json")
        if added:
            print(f"ledger: {added} earlier upload(s) recorded as posted")
        plans = pub.plan(con, args.videos, data_dir=data, now=now, slot=args.slot)
        for p in plans:
            print(f"{p.video}: {p.slot:%a %Y-%m-%d %H:%M} German time ({p.slot_utc}) "
                  f"| {p.title}")
            print(f"  YouTube private until the slot; TikTok folder: "
                  f"{p.tiktok_folder}/{p.tiktok_name}.mp4")
        if not args.go:
            print("dry run: add --go to upload and drop")
            return 0
        channel = config.env_value("YOUTUBE_CHANNEL_ID")
        if not channel:
            raise UsageError("YOUTUBE_CHANNEL_ID missing in the project's context/.env")
        if youtube is None:
            token = config.youtube_token()
            if not token or not token.exists():
                raise UsageError("no YouTube token: run engine/data/publish/yt_consent.py")
            youtube = pub.GoogleYouTube(token)
        tiktok = Path(args.tiktok_dir) if args.tiktok_dir else config.tiktok_dir()
        problems = pub.publish(con, plans, youtube=youtube, channel=channel, tiktok_dir=tiktok)
    except pub.PublishError as exc:
        raise UsageError(str(exc)) from exc
    for p in plans:
        print(f"  scheduled {p.video} for {p.slot:%Y-%m-%d %H:%M}, dropped "
              f"{p.tiktok_folder}/{p.tiktok_name}.mp4")
    for problem in problems:
        print(f"  ! {problem}")
    try:  # the uploads stand; a filing problem is only reported
        report_tidy(tiktok, pub.tidy_tiktok(tiktok))
    except (pub.PublishError, OSError) as exc:
        print(f"  ! tidy: {exc}")
    return 1 if problems else 0


def report_tidy(tiktok: Path, moves) -> None:
    for src, dst in moves:
        print(f"  filed {src.name} -> {dst.parent.relative_to(tiktok).as_posix()}/")


def cmd_tidy(args, con) -> int:
    from . import publish as pub

    tiktok = Path(args.tiktok_dir) if args.tiktok_dir else config.tiktok_dir()
    try:
        moves = pub.tidy_tiktok(tiktok, go=not args.dry_run)
    except (pub.PublishError, OSError) as exc:
        raise UsageError(f"tidy: {exc}") from exc
    report_tidy(tiktok, moves)
    print(f"{len(moves)} file(s) {'to file (dry run)' if args.dry_run else 'filed'} "
          f"under {pub.UNPOSTED}/")
    return 0


def cmd_cancel(args, con, *, youtube=None) -> int:
    from . import publish as pub

    try:
        channel = config.env_value("YOUTUBE_CHANNEL_ID") or ""
        if args.go and youtube is None:
            token = config.youtube_token()
            if not token or not token.exists():
                raise UsageError("no YouTube token: run engine/data/publish/yt_consent.py")
            youtube = pub.GoogleYouTube(token)
        tiktok = Path(args.tiktok_dir) if args.tiktok_dir else config.tiktok_dir()
        lines = pub.cancel(con, args.videos, youtube=youtube, channel=channel,
                           tiktok_dir=tiktok, go=args.go)
    except (pub.PublishError, OSError) as exc:
        raise UsageError(str(exc)) from exc
    for line in lines:
        print(line)
    if not args.go:
        print("dry run: add --go to take them off their slots")
    return 0


def cmd_reject(args, con) -> int:
    for raw in args.logins:
        login = raw.lower()
        cur = con.execute("UPDATE suggestions SET status = 'rejected', updated_at = ? "
                          "WHERE login = ?", (db.utcnow(), login))
        con.commit()
        print(f"{login}: {'rejected' if cur.rowcount else 'not in the suggestion list'}")
    return 0


# --- parser -----------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="clipengine", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)

    w = sub.add_parser("watch", help="poll Twitch and YouTube for the register")
    w.add_argument("--days", type=float, default=7, help="lookback window (default 7)")
    w.add_argument("--max-pages", type=int, default=10,
                   help="clip pages of 100 per window chunk (default 10)")
    w.add_argument("--chunk-hours", type=float, default=6,
                   help="clip window chunk; Twitch caps each query near 1,000 (default 6)")
    w.add_argument("--only", nargs="+", metavar="LOGIN", help="watch only these logins")

    ls = sub.add_parser("list", help="show stored VODs and top clips")
    ls.add_argument("--days", type=float, default=7)
    ls.add_argument("--streamer", metavar="LOGIN")
    ls.add_argument("--limit", type=int, default=10, help="clips per streamer (default 10)")

    s = sub.add_parser("suggest", help="rank streamers by viewer-clip views for GTA VI")
    s.add_argument("--since", default="48h", help="window start: 48h, 7d or ISO (default 48h)")
    s.add_argument("--until", help="window end (default now)")
    s.add_argument("--lang", default="en", help="clip language (default en)")
    s.add_argument("--top", type=int, default=10)
    s.add_argument("--chunk-hours", type=float, default=6)
    s.add_argument("--max-pages", type=int, default=10, help="pages of 100 per chunk")
    s.add_argument("--no-report", action="store_true", help="do not write data/reports/")

    a = sub.add_parser("approve", help="add approved streamers to the register")
    a.add_argument("logins", nargs="+", metavar="LOGIN")
    a.add_argument("--youtube", help="YouTube channel id (UC...)")
    a.add_argument("--layout")
    a.add_argument("--priority", type=int, default=3)
    a.add_argument("--language", default="en", help="used when the login was never suggested")

    r = sub.add_parser("reject", help="keep streamers out of future suggestions")
    r.add_argument("logins", nargs="+", metavar="LOGIN")

    f = sub.add_parser("fetch", help="download only the most-viewed stretches of finished VODs")
    f.add_argument("--streamer", nargs="+", metavar="LOGIN", help="only these logins")
    f.add_argument("--video", nargs="+", metavar="VOD_ID", help="only these Twitch VODs")
    f.add_argument("--days", type=float, default=2, help="VODs and clips of the last N days")
    f.add_argument("--top", type=int, default=5, help="strongest intervals per VOD (default 5)")
    f.add_argument("--min-views", type=int, default=50, help="summed clip views (default 50)")
    f.add_argument("--pad", type=float, default=5, help="seconds before and after (default 5)")
    f.add_argument("--max-len", type=float, default=120,
                   help="longest section in seconds (default 120)")
    f.add_argument("--dry-run", action="store_true", help="plan and print, download nothing")

    an = sub.add_parser("analyze", help="transcribe fetched sections, cut F1 moments, "
                                        "write review packages (needs --extra gpu)")
    an.add_argument("--section", nargs="+", type=int, metavar="ID", help="only these sections")
    an.add_argument("--redo", action="store_true", help="cut again (Whisper runs once)")
    an.add_argument("--length", type=float, default=55,
                    help="target length in seconds, filled with whole sentences (default 55)")

    j = sub.add_parser("judge", help="store Claude Code's verdict on a review package")
    j.add_argument("moment", type=int)
    j.add_argument("--file", required=True, help="review.json: verdict, spoiler, cutscene, "
                                                 "adult, category, hooks, title, notes")

    rn = sub.add_parser("render", help="cut list, 1080x1920 render and checks for a kept "
                                       "moment; a pass lands in data/ready/")
    rn.add_argument("moment", type=int)
    rn.add_argument("--style", choices=["a", "b", "c"], help="style set (default: rotates)")
    rn.add_argument("--no-caption-check", action="store_true",
                    help="skip hearing the render again with Whisper")
    rn.add_argument("--accept-band", metavar="REASON",
                    help="let this video's black / paused / menu stretches in the band "
                         "through, with the reason (a menu that is part of the joke)")
    rn.add_argument("--accept-edge", metavar="REASON",
                    help="let samples where the main object touches the edge of the "
                         "gameplay rect through, with the reason (overlay beyond it)")
    rn.add_argument("--caption-off", type=_span, action="append", metavar="FROM-TO",
                    help="no captions for words in this stretch (seconds of the section "
                         "file, as in transcript.txt): game radio or dialogue that would "
                         "read as the streamer's own words; repeatable")
    rn.add_argument("--main-at", type=_main_at, action="append", metavar="FROM-TO=X0-X2",
                    help="where the main object is in this stretch (section seconds, "
                         "source px), when the detector follows another one; repeatable")

    pb = sub.add_parser("publish", help="schedule READY videos on YouTube for the next free "
                                        "fixed slot and drop them into the TikTok folder")
    pb.add_argument("videos", nargs="+", help="ready ids, e.g. m23-f1, in slot order")
    pb.add_argument("--slot", help="'YYYY-MM-DD HH:MM' German time, one of the fixed slots "
                                   "(default: the next free one)")
    pb.add_argument("--tiktok-dir", help="default: ~/iCloudDrive/GTA6 TikTok")
    pb.add_argument("--go", action="store_true", help="upload and drop (default: dry run)")

    td = sub.add_parser("tidy", help="file TikTok drops left on top of the folder under "
                                     "Unposted/YYYY-MM/ (publish --go does this too); "
                                     "gepostet/ is the owner's, never touched")
    td.add_argument("--tiktok-dir", help="default: ~/iCloudDrive/GTA6 TikTok")
    td.add_argument("--dry-run", action="store_true", help="list, move nothing")

    cn = sub.add_parser("cancel", help="the owner's no: a booked video goes private on "
                                       "YouTube with no slot, its TikTok drop goes, the "
                                       "slot is free")
    cn.add_argument("videos", nargs="+", help="ready ids, e.g. m138-f1")
    cn.add_argument("--tiktok-dir", help="default: ~/iCloudDrive/GTA6 TikTok")
    cn.add_argument("--go", action="store_true", help="do it (default: dry run)")
    return p


COMMANDS = {"watch": cmd_watch, "list": cmd_list, "suggest": cmd_suggest,
            "approve": cmd_approve, "reject": cmd_reject, "fetch": cmd_fetch,
            "analyze": cmd_analyze, "judge": cmd_judge, "render": cmd_render,
            "publish": cmd_publish, "tidy": cmd_tidy, "cancel": cmd_cancel}


def main(argv: list[str] | None = None) -> int:
    try:  # Windows consoles default to cp1252; streamer names are often not
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError, OSError):
        pass
    args = build_parser().parse_args(argv)
    con = open_db()
    try:
        return COMMANDS[args.command](args, con)
    except (UsageError, register.RegisterError, TwitchError, fetch_mod.FetchError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    finally:
        con.close()


if __name__ == "__main__":
    raise SystemExit(main())
