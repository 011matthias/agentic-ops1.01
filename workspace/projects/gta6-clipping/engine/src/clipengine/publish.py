"""p2 publish: schedule a READY video on YouTube for a fixed slot and drop the same file,
with its text, into the owner's iCloud TikTok folder under that slot.

Owner 2026-11-19: TikTok and YouTube stay in sync (same video, same slot); descriptions
carry no Twitch link. Owner 2026-11-20: three a day at the best times for reach.
Only explicitly named videos, one post per video and platform, dry run unless --go.
"""

from __future__ import annotations

import json
import re
import shutil
import sqlite3
from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from typing import Protocol
from zoneinfo import ZoneInfo

from . import db

TZ = ZoneInfo("Europe/Berlin")
# 20:00, 00:00, 02:00 German time = 14, 18, 20 h US Eastern: Sprout TikTok 2-6 pm,
# Buffer TikTok 6-11 pm, Buffer YouTube 7-9 pm (research 2026-11-19)
SLOTS = (time(20, 0), time(0, 0), time(2, 0))
LEAD = timedelta(minutes=20)  # the upload has to be processed before it goes public
SCENE = {"fail": "gta6fails"}  # every other category: gta6funny
TAGS = ["gta 6", "gta6", "grand theft auto 6", "gta 6 gameplay", "gta 6 funny"]


class PublishError(Exception):
    pass


class YouTube(Protocol):
    def channel_id(self) -> str: ...
    def upload(self, video: Path, body: dict) -> str: ...
    def videos(self, ids: list[str]) -> list[dict]: ...
    def unschedule(self, video_id: str) -> None: ...


@dataclass
class Plan:
    video: str          # ready id, e.g. m23-f1
    file: Path
    slot: datetime      # aware, German time
    title: str
    description: str
    tags: list[str]

    @property
    def slot_utc(self) -> str:
        return db.iso(self.slot)

    @property
    def tiktok_name(self) -> str:
        return f"{self.slot:%Y-%m-%d %H-%M} {self.video}"

    @property
    def tiktok_folder(self) -> str:
        """Where the drop lands, relative to the TikTok folder."""
        return f"{UNPOSTED}/{self.slot:%Y-%m}"


def texts(edl: dict) -> tuple[str, str, list[str]]:
    """Title, description and tags; the description is also the TikTok caption."""
    title, name = edl["title"], edl["display_name"]
    if name.lower() not in title.lower():
        raise PublishError(f"{edl['id']}: title does not name {name}")
    tag = re.sub(r"[^a-z0-9]", "", name.lower())
    scene = SCENE.get(edl.get("category") or "", "gta6funny")
    description = f"{title}\n\n#gta6 #{tag} #{scene} #gta6clips"
    if "twitch.tv" in title or "twitch.tv" in description:
        raise PublishError(f"{edl['id']}: no Twitch link in the text (owner 2026-11-19)")
    return title, description, [*TAGS, name, f"{name} gta 6"]


def slot_times(now: datetime, days: int = 14):
    """Every fixed slot after now + LEAD, in order."""
    start = now.astimezone(TZ).date()
    for offset in range(days):
        day = start + timedelta(days=offset)
        for t in sorted(SLOTS):
            moment = datetime.combine(day, t, tzinfo=TZ)
            if moment > now + LEAD:
                yield moment


def parse_slot(text: str, now: datetime) -> datetime:
    """'2026-11-21 02:00' in German time; must be one of the fixed slots, in the future."""
    try:
        moment = datetime.strptime(text.strip(), "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
    except ValueError as exc:
        raise PublishError(f"slot '{text}': use 'YYYY-MM-DD HH:MM' (German time)") from exc
    if moment.timetz().replace(tzinfo=None) not in SLOTS:
        raise PublishError(f"slot '{text}' is not a fixed slot "
                           f"({', '.join(f'{t:%H:%M}' for t in SLOTS)})")
    if moment <= now + LEAD:
        raise PublishError(f"slot '{text}' is less than {LEAD} away")
    return moment


def taken_slots(con: sqlite3.Connection) -> set[str]:
    return {r["slot_utc"] for r in con.execute(
        "SELECT slot_utc FROM posts WHERE platform = 'youtube' AND slot_utc IS NOT NULL")}


def import_ledger(con: sqlite3.Connection, path: Path) -> int:
    """Uploads made by hand before this command (publish/youtube.json) count as posted."""
    if not path.exists():
        return 0
    added = 0
    with con:
        for video, entry in json.loads(path.read_text(encoding="utf-8")).items():
            cur = con.execute(
                "INSERT OR IGNORE INTO posts (video, platform, remote_id, slot_utc, title, "
                "created_at) VALUES (?, 'youtube', ?, ?, ?, ?)",
                (video, entry["video_id"], entry.get("publish_at"), entry["title"], db.utcnow()))
            added += cur.rowcount
    return added


@dataclass(frozen=True)
class Source:
    """Where a video's cut comes from: its top clip, and its stretch of the VOD if known."""
    top_clip_id: str
    vod: str | None
    start: float
    end: float

    def same_moment(self, other: Source) -> bool:
        return self.top_clip_id == other.top_clip_id or bool(
            self.vod and self.vod == other.vod
            and self.start < other.end and other.start < self.end)


def source_of(con: sqlite3.Connection, edl: dict) -> Source:
    """A clip-path cut is placed on its VOD once the VOD is public (watch fills vod_offset):
    caseoh_'s clips came back from his VOD as new moments, 2026-11-20 (m40 = m9)."""
    src = edl.get("source") or {}
    if not src.get("top_clip_id"):
        raise PublishError(f"{edl['id']}: edl.json names no source, the double check needs one")
    length = edl["out_s"] - edl["in_s"]
    if src.get("kind") == "vod":
        return Source(src["top_clip_id"], src["video_id"], src["vod_start_s"],
                      src["vod_start_s"] + length)
    clip = con.execute("SELECT video_id, vod_offset, duration_s FROM crowd_clips "
                       "WHERE clip_id = ?", (src["top_clip_id"],)).fetchone()
    if clip is None or clip["video_id"] is None or clip["vod_offset"] is None:
        return Source(src["top_clip_id"], None, 0.0, 0.0)
    start = clip["vod_offset"] - clip["duration_s"] + edl["in_s"]  # vod_offset = clip end
    return Source(src["top_clip_id"], clip["video_id"], start, start + length)


def _edl(data_dir: Path, video: str) -> dict | None:
    path = data_dir / "ready" / video / "edl.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def posted_sources(con: sqlite3.Connection, data_dir: Path) -> dict[str, Source]:
    out = {}
    for r in con.execute("SELECT DISTINCT video FROM posts ORDER BY video"):
        edl = _edl(data_dir, r["video"])
        if edl is None:
            raise PublishError(f"{r['video']} is posted but ready/{r['video']}/edl.json is "
                               f"gone, so new videos cannot be checked against it")
        out[r["video"]] = source_of(con, edl)
    return out


def plan(con: sqlite3.Connection, videos: list[str], *, data_dir: Path, now: datetime,
         slot: str | None = None) -> list[Plan]:
    if slot and len(videos) != 1:
        raise PublishError("--slot takes exactly one video")
    taken, plans = taken_slots(con), []
    free = (s for s in slot_times(now) if db.iso(s) not in taken)
    seen = posted_sources(con, data_dir)
    for video in videos:
        posted = con.execute("SELECT remote_id FROM posts WHERE video = ? AND platform = "
                             "'youtube'", (video,)).fetchone()
        if posted:
            raise PublishError(f"{video} is already on YouTube ({posted['remote_id']})")
        folder = data_dir / "ready" / video
        file, edl = folder / f"{video}.mp4", _edl(data_dir, video)
        if not file.exists() or edl is None:
            raise PublishError(f"{video} is not READY (no {file.name} or edl.json)")
        source = source_of(con, edl)
        twin = next((v for v, s in seen.items() if s.same_moment(source)), None)
        if twin:
            raise PublishError(f"{video} shows the same moment as {twin}, "
                               f"{'already posted' if twin not in videos else 'in this run'}")
        seen[video] = source
        title, description, tags = texts(edl)
        when = parse_slot(slot, now) if slot else next(free)
        if db.iso(when) in taken:
            raise PublishError(f"slot {when:%Y-%m-%d %H:%M} is already booked")
        taken.add(db.iso(when))
        plans.append(Plan(video, file, when, title, description, tags))
    return plans


def body(p: Plan) -> dict:
    return {
        "snippet": {"title": p.title, "description": p.description, "categoryId": "20",
                    "tags": p.tags, "defaultLanguage": "en", "defaultAudioLanguage": "en"},
        "status": {"privacyStatus": "private", "publishAt": p.slot_utc,
                   "selfDeclaredMadeForKids": False, "containsSyntheticMedia": False,
                   "embeddable": True},
    }


# Owner 2026-12-08: drops land in Unposted/YYYY-MM/; the owner moves each one to
# gepostet/ by hand once it is up on both platforms. The engine never touches gepostet/.
UNPOSTED = "Unposted"
DROP_NAME = re.compile(r"^(\d{4}-\d{2})-\d{2} \d{2}-\d{2} .+\.(?:mp4|txt)$")


def drop_tiktok(p: Plan, dest: Path) -> Path:
    """The same file plus a copy-ready caption, named so the owner sees when to post."""
    folder = dest / p.tiktok_folder
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{p.tiktok_name}.mp4"
    shutil.copyfile(p.file, target)
    text = f"TITEL\n{p.title}\n\nBESCHREIBUNG\n{p.description}\n"
    (folder / f"{p.tiktok_name}.txt").write_text(text, encoding="utf-8", newline="\r\n")
    if target.stat().st_size != p.file.stat().st_size:
        raise PublishError(f"{target.name}: copy size differs from {p.file.name}")
    return target


def tidy_tiktok(dest: Path, *, go: bool = True) -> list[tuple[Path, Path]]:
    """File drops left on top of the TikTok folder under Unposted/YYYY-MM/.

    Only names drop_tiktok writes ("YYYY-MM-DD HH-MM id.mp4|txt") move, only from the
    top level; subfolders (Unposted/, gepostet/) and the owner's other files stay put,
    and nothing is ever overwritten.
    """
    moves: list[tuple[Path, Path]] = []
    if not dest.is_dir():
        return moves
    for f in sorted(dest.iterdir()):
        m = DROP_NAME.match(f.name)
        if not m or not f.is_file():
            continue
        target = dest / UNPOSTED / m[1] / f.name
        if target.exists():
            raise PublishError(f"{UNPOSTED}/{m[1]}/{f.name} already exists; not overwriting")
        moves.append((f, target))
        if go:
            target.parent.mkdir(parents=True, exist_ok=True)
            f.rename(target)
    return moves


def publish(con: sqlite3.Connection, plans: list[Plan], *, youtube: YouTube, channel: str,
            tiktok_dir: Path) -> list[str]:
    """Upload, record, drop, then read every upload back; returns the read-back problems."""
    mine = youtube.channel_id()
    if mine != channel:
        raise PublishError(f"the YouTube token is for {mine}, not the configured channel")
    uploaded: dict[str, Plan] = {}
    for p in plans:
        remote = youtube.upload(p.file, body(p))
        with con:
            con.execute("INSERT INTO posts (video, platform, remote_id, slot_utc, title, "
                        "created_at) VALUES (?, 'youtube', ?, ?, ?, ?)",
                        (p.video, remote, p.slot_utc, p.title, db.utcnow()))
        uploaded[remote] = p
        target = drop_tiktok(p, tiktok_dir)
        with con:
            con.execute("INSERT INTO posts (video, platform, remote_id, slot_utc, title, "
                        "created_at) VALUES (?, 'tiktok', ?, ?, ?, ?)",
                        (p.video, target.name, p.slot_utc, p.title, db.utcnow()))
    problems = []
    back = {v["id"]: v for v in youtube.videos(list(uploaded))}
    for remote, p in uploaded.items():
        v = back.get(remote)
        if v is None:
            problems.append(f"{p.video}: {remote} not found on read-back")
            continue
        st, sn = v["status"], v["snippet"]
        if st.get("privacyStatus") != "private" or st.get("publishAt") != p.slot_utc:
            problems.append(f"{p.video}: read back {st.get('privacyStatus')} / "
                            f"{st.get('publishAt')}, expected private / {p.slot_utc}")
        if sn.get("channelId") != channel or "twitch.tv" in sn.get("description", ""):
            problems.append(f"{p.video}: wrong channel or a Twitch link on read-back")
    return problems


def cancel(con: sqlite3.Connection, videos: list[str], *, youtube: YouTube | None,
           channel: str, tiktok_dir: Path, go: bool) -> list[str]:
    """The owner's "no" (2026-12-08: book unless the owner says no) takes videos back off
    their slots.

    YouTube: the upload stays on the channel, private with no publishAt, read back before
    anything else changes. TikTok: the drop and its caption leave the folder (the file in
    ready/ stays). Then the posts rows go, so the slot is free again. A drop the owner
    already moved to gepostet/ is left alone and reported.
    """
    booked: dict[str, dict[str, str]] = {}
    for video in videos:
        rows = dict(con.execute("SELECT platform, remote_id FROM posts WHERE video = ?",
                                (video,)).fetchall())
        if not rows.get("youtube"):
            raise PublishError(f"{video} is not booked on YouTube")
        booked[video] = rows
    if not go:
        return [f"{v}: would go private on YouTube with no slot, its TikTok drop removed, "
                f"its slot freed" for v in booked]
    assert youtube is not None
    mine = youtube.channel_id()
    if mine != channel:
        raise PublishError(f"the YouTube token is for {mine}, not the configured channel")
    lines = []
    for video, rows in booked.items():
        remote = rows["youtube"]
        youtube.unschedule(remote)
        back = {v["id"]: v for v in youtube.videos([remote])}.get(remote) or {}
        st = back.get("status", {})
        if st.get("privacyStatus") != "private" or st.get("publishAt"):
            raise PublishError(f"{video}: read back {st.get('privacyStatus')} / "
                               f"{st.get('publishAt')}, expected private with no slot; "
                               f"its drop and booking are unchanged")
        line = f"{video}: private on YouTube with no slot (read back)"
        stem = Path(rows["tiktok"]).stem if rows.get("tiktok") else None
        if stem:
            drops = [f for f in [*tiktok_dir.glob(f"{UNPOSTED}/*/{stem}.*"),
                                 *tiktok_dir.glob(f"{stem}.*")]
                     if f.is_file() and f.suffix in (".mp4", ".txt")]
            for f in drops:
                f.unlink()
            line += (f", TikTok drop removed ({len(drops)} files)" if drops else
                     ", TikTok drop no longer in Unposted/: already on TikTok? "
                     "take it down there")
        with con:
            con.execute("DELETE FROM posts WHERE video = ?", (video,))
        lines.append(line + ", slot free")
    return lines


class GoogleYouTube:
    """The YouTube Data API with the owner's OAuth token (youtube.upload scope)."""

    def __init__(self, token: Path):
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build

        creds = Credentials.from_authorized_user_file(str(token))
        self.scopes = list(creds.scopes or [])
        if "https://www.googleapis.com/auth/youtube.upload" not in self.scopes:
            raise PublishError(f"{token.name} lacks the youtube.upload scope")
        self.api = build("youtube", "v3", credentials=creds)

    def channel_id(self) -> str:
        items = self.api.channels().list(part="id", mine=True).execute().get("items", [])
        return ",".join(i["id"] for i in items)

    def upload(self, video: Path, body: dict) -> str:
        from googleapiclient.http import MediaFileUpload

        media = MediaFileUpload(str(video), mimetype="video/mp4", resumable=True,
                                chunksize=8 * 1024 * 1024)
        req = self.api.videos().insert(part="snippet,status", body=body, media_body=media)
        resp = None
        while resp is None:
            _, resp = req.next_chunk()
        return resp["id"]

    def videos(self, ids: list[str]) -> list[dict]:
        if not ids:
            return []
        return self.api.videos().list(part="snippet,status",
                                      id=",".join(ids)).execute().get("items", [])

    def unschedule(self, video_id: str) -> None:
        """Private with no publishAt: an update replaces the whole status part."""
        if "https://www.googleapis.com/auth/youtube.force-ssl" not in self.scopes:
            raise PublishError("the token lacks youtube.force-ssl: run yt_consent.py")
        self.api.videos().update(part="status", body={"id": video_id, "status": {
            "privacyStatus": "private", "selfDeclaredMadeForKids": False,
            "embeddable": True}}).execute()


def now_utc() -> datetime:
    return datetime.now(timezone.utc)
