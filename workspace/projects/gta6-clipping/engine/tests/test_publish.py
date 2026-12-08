"""p2 publish through the CLI: fixed slots, YouTube publishAt, the TikTok folder, no doubles."""

from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest

from clipengine import cli, config, db
from clipengine.cli import UsageError

NOW = datetime(2026, 11, 20, 15, 0, tzinfo=timezone.utc)  # 16:00 German time, a Friday
CHANNEL = "UCtest"


def run(argv, con, **inject):
    args = cli.build_parser().parse_args(argv)
    return cli.COMMANDS[args.command](args, con, **inject)


def make_ready(vid, *, title="KaiCenat runs from the cops in GTA 6", category="chaos",
               source=None, in_s=2.0, out_s=42.0):
    folder = config.data_dir() / "ready" / vid
    folder.mkdir(parents=True)
    (folder / f"{vid}.mp4").write_bytes(b"\0" * 64)
    source = source or {"kind": "clip", "video_id": None, "top_clip_id": f"clip-{vid}",
                        "vod_start_s": None}
    (folder / "edl.json").write_text(json.dumps({
        "id": vid, "title": title, "category": category, "display_name": "KaiCenat",
        "source": source, "in_s": in_s, "out_s": out_s}), encoding="utf-8")


def vod_source(top, start, vod="v1"):
    return {"kind": "vod", "video_id": vod, "top_clip_id": top, "vod_start_s": start}


class FakeYouTube:
    """Data API stand-in: uploads land in a store that videos() reads back."""

    def __init__(self, channel=CHANNEL, keep_publish_at=True, honor_unschedule=True):
        self.channel, self.keep, self.honor = channel, keep_publish_at, honor_unschedule
        self.uploads: list[tuple[str, dict]] = []
        self.store: dict[str, dict] = {}

    def channel_id(self):
        return self.channel

    def upload(self, video, body):
        rid = f"yt{len(self.uploads) + 1}"
        self.uploads.append((video.name, body))
        status = {k: v for k, v in body["status"].items() if self.keep or k != "publishAt"}
        self.store[rid] = {"id": rid, "status": status,
                           "snippet": {**body["snippet"], "channelId": self.channel}}
        return rid

    def videos(self, ids):
        return [self.store[i] for i in ids if i in self.store]

    def unschedule(self, rid):
        if self.honor:
            self.store[rid]["status"] = {"privacyStatus": "private"}


@pytest.fixture
def pub(con, tmp_path, monkeypatch):
    monkeypatch.setenv("YOUTUBE_CHANNEL_ID", CHANNEL)
    monkeypatch.setenv("CLIPENGINE_TIKTOK_DIR", str(tmp_path / "tiktok"))
    return con


def test_a_dry_run_plans_the_next_free_slots_and_touches_nothing(pub, tmp_path, capsys):
    make_ready("m1-f1")
    make_ready("m2-f1")
    yt = FakeYouTube()
    assert run(["publish", "m1-f1", "m2-f1"], pub, youtube=yt, now=NOW) == 0
    out = capsys.readouterr().out
    assert "m1-f1: Fri 2026-11-20 20:00 German time (2026-11-20T19:00:00Z)" in out
    assert "m2-f1: Sat 2026-11-21 00:00 German time (2026-11-20T23:00:00Z)" in out
    assert "dry run" in out
    assert yt.uploads == [] and not (tmp_path / "tiktok").exists()


def test_go_schedules_youtube_and_drops_the_same_slot_into_the_tiktok_folder(pub, tmp_path,
                                                                             capsys):
    make_ready("m1-f1", category="fail")
    yt = FakeYouTube()
    assert run(["publish", "m1-f1", "--go"], pub, youtube=yt, now=NOW) == 0
    ((name, body),) = yt.uploads
    assert name == "m1-f1.mp4"
    assert body["status"]["privacyStatus"] == "private"
    assert body["status"]["publishAt"] == "2026-11-20T19:00:00Z"
    text = "KaiCenat runs from the cops in GTA 6\n\n#gta6 #kaicenat #gta6fails #gta6clips"
    assert body["snippet"]["description"] == text  # owner 2026-11-19: no Twitch link
    drop = tmp_path / "tiktok" / "Unposted" / "2026-11"  # owner 2026-12-08
    assert (drop / "2026-11-20 20-00 m1-f1.mp4").stat().st_size == 64
    assert text in (drop / "2026-11-20 20-00 m1-f1.txt").read_text(encoding="utf-8")
    rows = pub.execute("SELECT platform, remote_id, slot_utc FROM posts ORDER BY id").fetchall()
    assert [tuple(r) for r in rows] == [
        ("youtube", "yt1", "2026-11-20T19:00:00Z"),
        ("tiktok", "2026-11-20 20-00 m1-f1.mp4", "2026-11-20T19:00:00Z")]
    assert "scheduled m1-f1 for 2026-11-20 20:00" in capsys.readouterr().out


def test_a_video_goes_up_once_and_its_slot_stays_booked(pub, capsys):
    make_ready("m1-f1")
    make_ready("m2-f1")
    yt = FakeYouTube()
    run(["publish", "m1-f1", "--go"], pub, youtube=yt, now=NOW)
    with pytest.raises(UsageError, match="m1-f1 is already on YouTube \\(yt1\\)"):
        run(["publish", "m1-f1", "--go"], pub, youtube=yt, now=NOW)
    capsys.readouterr()
    assert run(["publish", "m2-f1"], pub, youtube=yt, now=NOW) == 0
    assert "m2-f1: Sat 2026-11-21 00:00" in capsys.readouterr().out
    assert len(yt.uploads) == 1


def test_uploads_made_before_this_command_count_as_posted(pub):
    # 2026-11-19: the first six went up through a one-off script that kept publish/youtube.json
    make_ready("m1-f1")
    ledger = config.data_dir() / "publish" / "youtube.json"
    ledger.parent.mkdir(parents=True)
    ledger.write_text(json.dumps({"m1-f1": {"video_id": "old", "title": "t"}}),
                      encoding="utf-8")
    with pytest.raises(UsageError, match="already on YouTube \\(old\\)"):
        run(["publish", "m1-f1", "--go"], pub, youtube=FakeYouTube(), now=NOW)


def test_a_moment_already_posted_from_the_same_source_is_refused(pub, capsys):
    # caseoh_ 2026-11-20: m9 went up from a clip; once his VOD was public the same moment came
    # back from the VOD as m40 (same top clip) and could have been posted twice
    pub.execute("INSERT INTO streamers (login, display_name, language, updated_at) "
                "VALUES ('kaicenat', 'KaiCenat', 'en', 'now')")
    db.upsert_clip(pub, {"clip_id": "c9", "streamer": "kaicenat", "video_id": "v1",
                         "vod_offset": 25089, "duration_s": 35.6, "view_count": 29023,
                         "game_id": "g", "language": "en", "title": "t", "creator_id": "x",
                         "url": "u", "created_at": "2026-11-19T20:00:00Z"})
    make_ready("m9-f1", source={"kind": "clip", "video_id": None, "top_clip_id": "c9",
                                "vod_start_s": None}, in_s=1.0, out_s=30.0)  # VOD 25054-25083
    yt = FakeYouTube()
    assert run(["publish", "m9-f1", "--go"], pub, youtube=yt, now=NOW) == 0
    make_ready("m40-f1", source=vod_source("c9", 25040.0))
    make_ready("m41-f1", source=vod_source("other", 25070.0))  # another top clip, same stretch
    make_ready("m42-f1", source=vod_source("c42", 26000.0))    # elsewhere on the VOD
    make_ready("m43-f1", source=vod_source("c43", 26010.0))    # overlaps m42
    for vid in ("m40-f1", "m41-f1"):
        with pytest.raises(UsageError, match=f"{vid} shows the same moment as m9-f1, "
                                             f"already posted"):
            run(["publish", vid], pub, youtube=yt, now=NOW)
    with pytest.raises(UsageError, match="m43-f1 shows the same moment as m42-f1, in this run"):
        run(["publish", "m42-f1", "m43-f1"], pub, youtube=yt, now=NOW)
    capsys.readouterr()
    assert run(["publish", "m42-f1", "--go"], pub, youtube=yt, now=NOW) == 0
    assert [name for name, _ in yt.uploads] == ["m9-f1.mp4", "m42-f1.mp4"]


def test_a_posted_video_without_its_edl_blocks_publishing(pub):
    make_ready("m1-f1")
    run(["publish", "m1-f1", "--go"], pub, youtube=FakeYouTube(), now=NOW)
    (config.data_dir() / "ready" / "m1-f1" / "edl.json").unlink()
    make_ready("m2-f1")
    with pytest.raises(UsageError, match="m1-f1 is posted but ready/m1-f1/edl.json is gone"):
        run(["publish", "m2-f1"], pub, youtube=FakeYouTube(), now=NOW)


def test_a_token_for_another_channel_uploads_nothing(pub):
    make_ready("m1-f1")
    yt = FakeYouTube(channel="UCother")
    with pytest.raises(UsageError, match="not the configured channel"):
        run(["publish", "m1-f1", "--go"], pub, youtube=yt, now=NOW)
    assert yt.uploads == []
    assert pub.execute("SELECT COUNT(*) FROM posts").fetchone()[0] == 0


@pytest.mark.parametrize("argv, now, said", [
    (["--slot", "2026-11-20 21:00"], NOW, "not a fixed slot"),
    (["--slot", "2026-11-20 02:00"], NOW, "less than"),          # already past
    (["--slot", "2026-11-20 20:00"],                             # 10 minutes away
     datetime(2026, 11, 20, 18, 50, tzinfo=timezone.utc), "less than"),
])
def test_a_slot_off_the_grid_or_too_close_is_refused(pub, argv, now, said):
    make_ready("m1-f1")
    with pytest.raises(UsageError, match=said):
        run(["publish", "m1-f1", *argv], pub, youtube=FakeYouTube(), now=now)


def test_a_slot_too_close_to_process_moves_to_the_next_one(pub, capsys):
    make_ready("m1-f1")
    late = datetime(2026, 11, 20, 18, 50, tzinfo=timezone.utc)  # 19:50 German time
    assert run(["publish", "m1-f1"], pub, youtube=FakeYouTube(), now=late) == 0
    assert "m1-f1: Sat 2026-11-21 00:00" in capsys.readouterr().out


def test_a_title_without_the_streamer_is_refused(pub):
    make_ready("m1-f1", title="Someone runs from the cops in GTA 6")
    with pytest.raises(UsageError, match="does not name KaiCenat"):
        run(["publish", "m1-f1"], pub, youtube=FakeYouTube(), now=NOW)


def test_a_read_back_without_the_slot_fails_the_run(pub, capsys):
    yt = FakeYouTube(keep_publish_at=False)
    make_ready("m1-f1")
    assert run(["publish", "m1-f1", "--go"], pub, youtube=yt, now=NOW) == 1
    assert "expected private / 2026-11-20T19:00:00Z" in capsys.readouterr().out


# --- the Unposted folder (owner 2026-12-08) -----------------------------------------
# New drops go to Unposted/YYYY-MM/; the owner moves them to gepostet/ by hand once they
# are up on both platforms. tidy only files drops left on top (the old place).

def put(folder, *names):
    folder.mkdir(parents=True, exist_ok=True)
    for name in names:
        (folder / name).write_text("x", encoding="utf-8")


def names(folder):
    return sorted(p.name for p in folder.iterdir() if p.is_file())


def test_the_drop_lands_in_unposted_under_its_german_month(tmp_path):
    from clipengine import publish

    src = tmp_path / "m1-f1.mp4"
    src.write_bytes(b"\0" * 8)
    slot = datetime(2026, 12, 1, 0, 0, tzinfo=publish.TZ)  # still 2026-11-30 in UTC
    plan = publish.Plan("m1-f1", src, slot, "t", "d", [])
    target = publish.drop_tiktok(plan, tmp_path / "tiktok")
    folder = tmp_path / "tiktok" / "Unposted" / "2026-12"
    assert target == folder / "2026-12-01 00-00 m1-f1.mp4"
    assert names(folder) == ["2026-12-01 00-00 m1-f1.mp4", "2026-12-01 00-00 m1-f1.txt"]


def test_tidy_files_top_level_drops_by_month_whatever_their_slot(pub, tmp_path, capsys):
    folder = tmp_path / "tiktok"
    put(folder, "2026-10-31 20-00 m1-f1.mp4", "2026-10-31 20-00 m1-f1.txt",
        "2026-11-20 20-00 m3-f1.mp4",   # tonight: unposted too
        "m5-f1.mp4", "notes.txt")       # not drop names: the owner's own files stay
    assert run(["tidy"], pub) == 0
    unposted = folder / "Unposted"
    assert names(unposted / "2026-10") == ["2026-10-31 20-00 m1-f1.mp4",
                                           "2026-10-31 20-00 m1-f1.txt"]
    assert names(unposted / "2026-11") == ["2026-11-20 20-00 m3-f1.mp4"]
    assert names(folder) == ["m5-f1.mp4", "notes.txt"]
    assert "3 file(s) filed under Unposted/" in capsys.readouterr().out


def test_tidy_leaves_what_the_owner_sorted_alone(pub, tmp_path):
    folder = tmp_path / "tiktok"
    put(folder / "gepostet" / "2026-11", "2026-11-19 20-00 m1-f1.mp4")
    put(folder / "Unposted" / "2026-11", "2026-11-23 00-00 m2-f1.mp4")
    assert run(["tidy"], pub) == 0
    assert names(folder / "gepostet" / "2026-11") == ["2026-11-19 20-00 m1-f1.mp4"]
    assert names(folder / "Unposted" / "2026-11") == ["2026-11-23 00-00 m2-f1.mp4"]


def test_tidy_dry_run_moves_nothing_and_never_overwrites(pub, tmp_path):
    folder = tmp_path / "tiktok"
    put(folder, "2026-11-19 20-00 m1-f1.mp4")
    assert run(["tidy", "--dry-run"], pub) == 0
    assert names(folder) == ["2026-11-19 20-00 m1-f1.mp4"]
    put(folder / "Unposted" / "2026-11", "2026-11-19 20-00 m1-f1.mp4")
    with pytest.raises(UsageError, match="not overwriting"):
        run(["tidy"], pub)
    assert names(folder) == ["2026-11-19 20-00 m1-f1.mp4"]


def test_publish_go_drops_into_unposted_and_never_into_gepostet(pub, tmp_path, capsys):
    folder = tmp_path / "tiktok"
    put(folder, "2026-11-19 20-00 m0-f1.mp4", "2026-11-19 20-00 m0-f1.txt")  # old top drop
    make_ready("m1-f1")
    assert run(["publish", "m1-f1", "--go"], pub, youtube=FakeYouTube(), now=NOW) == 0
    assert names(folder) == []
    assert names(folder / "Unposted" / "2026-11") == [
        "2026-11-19 20-00 m0-f1.mp4", "2026-11-19 20-00 m0-f1.txt",
        "2026-11-20 20-00 m1-f1.mp4", "2026-11-20 20-00 m1-f1.txt"]
    assert not (folder / "gepostet").exists()
    out = capsys.readouterr().out
    assert "dropped Unposted/2026-11/2026-11-20 20-00 m1-f1.mp4" in out
    assert "filed 2026-11-19 20-00 m0-f1.mp4 -> Unposted/2026-11/" in out


# --- the owner's no (owner 2026-12-08: book unless the owner says no) ----------------

def test_cancel_takes_a_booked_video_off_its_slot_and_frees_it(pub, tmp_path, capsys):
    make_ready("m1-f1")
    make_ready("m2-f1")
    yt = FakeYouTube()
    run(["publish", "m1-f1", "--go"], pub, youtube=yt, now=NOW)
    drop = tmp_path / "tiktok" / "Unposted" / "2026-11"
    assert run(["cancel", "m1-f1"], pub, youtube=yt) == 0  # dry run changes nothing
    assert yt.store["yt1"]["status"]["publishAt"] == "2026-11-20T19:00:00Z"
    assert len(names(drop)) == 2
    capsys.readouterr()
    assert run(["cancel", "m1-f1", "--go"], pub, youtube=yt) == 0
    assert yt.store["yt1"]["status"] == {"privacyStatus": "private"}
    assert names(drop) == []
    assert pub.execute("SELECT COUNT(*) FROM posts").fetchone()[0] == 0
    assert "m1-f1: private on YouTube with no slot (read back), TikTok drop removed " \
           "(2 files), slot free" in capsys.readouterr().out
    assert (config.data_dir() / "ready" / "m1-f1" / "m1-f1.mp4").exists()
    assert run(["publish", "m2-f1"], pub, youtube=yt, now=NOW) == 0
    assert "m2-f1: Fri 2026-11-20 20:00" in capsys.readouterr().out  # the slot is free


def test_cancel_refuses_a_video_that_is_not_booked(pub):
    make_ready("m1-f1")
    with pytest.raises(UsageError, match="m1-f1 is not booked on YouTube"):
        run(["cancel", "m1-f1", "--go"], pub, youtube=FakeYouTube())


def test_cancel_changes_nothing_else_when_youtube_still_has_the_slot(pub, tmp_path):
    make_ready("m1-f1")
    yt = FakeYouTube(honor_unschedule=False)
    run(["publish", "m1-f1", "--go"], pub, youtube=yt, now=NOW)
    with pytest.raises(UsageError, match="expected private with no slot"):
        run(["cancel", "m1-f1", "--go"], pub, youtube=yt)
    assert len(names(tmp_path / "tiktok" / "Unposted" / "2026-11")) == 2
    assert pub.execute("SELECT COUNT(*) FROM posts").fetchone()[0] == 2


def test_cancel_leaves_a_drop_the_owner_already_moved_alone(pub, tmp_path, capsys):
    make_ready("m1-f1")
    yt = FakeYouTube()
    run(["publish", "m1-f1", "--go"], pub, youtube=yt, now=NOW)
    folder = tmp_path / "tiktok"
    posted = folder / "gepostet" / "2026-11"
    posted.mkdir(parents=True)
    for f in (folder / "Unposted" / "2026-11").iterdir():
        f.rename(posted / f.name)
    capsys.readouterr()
    assert run(["cancel", "m1-f1", "--go"], pub, youtube=yt) == 0
    assert len(names(posted)) == 2
    assert "already on TikTok? take it down there" in capsys.readouterr().out
