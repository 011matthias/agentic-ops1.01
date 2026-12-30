# GTA6 daily run

**HALTED (owner 2026-12-30: "abort all gta runs in future, put it on halt").** A
session started from this file does nothing: no fetch, render, publish, tidy or
cancel. Reply in one line that the GTA6 run is on halt, then exit. The Windows task
`GTA6DailyRun` is disabled. Only a new owner order lifts the halt; that order removes
this paragraph and re-enables the task in the same change.

One Claude Code session a day fills the next three fixed slots (owner 2026-12-03:
"daily run"). The Windows task `GTA6DailyRun` starts it at 13:00 through the
machine-local launcher `~/.local/bin/gta6-daily.ps1`, which reads this file from
`origin/main` and opens Claude Code in a minimized window of the primary checkout.
The run uses no MCP server: the launcher passes `--settings` with every `.mcp.json`
server disabled, because an unapproved server there stops the minimized session at
an approval screen nobody sees. A task start missed while the PC sleeps runs a few
minutes after it wakes. Remote Control lists the session in the Claude app, so the
previews and the closing message reach the owner's phone, and his "no" reaches the
session. Answer in plain English.

## Standing owner rules

- Book unless the owner says no (owner 2026-12-08, replacing the per-video yes): send
  the 720p previews with SendUserFile, then book every video that passed step 8 right
  away. YouTube keeps it private until its slot, so a "no" before the slot keeps it off
  the channel. Do not wait for a yes; never book again a video the owner said no to.
- English clips. The title names the streamer as in the register; the hook names
  GTA6. About one minute, never over 60 s.
- Gameplay fills the lower band, the main object stays fully visible, no blur.
  `--accept-band REASON` only for a menu that is part of the moment (weapon wheel in
  a fight, in-game phone app); `--accept-edge REASON` only for an object at the edge
  of a gameplay rect that stops before the streamer's cam or overlay, and only after
  looking at stills at the flagged times.
- Reject: anything that is not GTA gameplay (VODs also carry other games, chat, the
  PS5 home screen, browser games, esports co-streams), strip clubs, sex scenes,
  nudity, cutscenes, finale spoilers and the end credits, and moments that mock a
  real person.
- Slots 20:00, 00:00 and 02:00 German time; `clipengine publish` takes the next free
  one. YouTube is scheduled by `publishAt`; the owner posts TikTok from the iCloud
  folder at the time in the file name.
- No API LLM costs: judging happens in this session, from contact sheets and
  transcripts.
- The repo is public: no tokens, addresses, account, channel or video ids in tracked
  files.

## Steps

0. **Worktree.** Work in `../agentic-ops1-gta6-daily`, detached on `origin/main`:
   `git worktree add --detach <path> origin/main` if it is missing, otherwise
   `git -C <path> fetch origin` and `git -C <path> switch --detach origin/main`. Run
   the engine as `uv run --directory <path>\workspace\projects\gta6-clipping\engine
   [--extra gpu|publish|dev] clipengine ...` with `$env:VIRTUAL_ENV=''`. Data and the
   gitignored context come from the primary checkout on their own. Absolute paths,
   no Set-Location. A code or config change goes on its own `client/gta6-clipping/...`
   branch in that worktree, PR, merge on green.
1. **Leftovers.** READY videos from an earlier day that were never posted (in
   `engine/data/ready/`, no row in the `posts` table) are not offered any more: a
   moment a day old is already a late copy on YouTube (owner 2026-12-07, see step 3).
   They stay in `ready/`; nothing is deleted. Then `clipengine tidy`: a drop left on
   top of the iCloud folder moves with its caption to `Unposted/YYYY-MM/`, where
   publish `--go` puts every new drop. The owner moves a drop to `gepostet/` himself
   once it is up on both platforms (owner 2026-12-08); never move anything into
   `gepostet/` and never touch it. Run tidy and publish from the PowerShell tool: from
   the Bash tool an iCloud move reported success and did not land (2026-12-05).
2. **Watch.** `clipengine watch`.
3. **Fetch.** `clipengine fetch --days 1 --top 3 --min-views 800 --dry-run`. If it
   plans fewer than 8 sections, lower `--min-views` to 300, then to 100. Then run it
   without `--dry-run`. Already fetched sections are skipped. Same day only (owner
   2026-12-07): 21 Shorts of the biggest streamers, posted 1-4 days after the moment,
   got 17 YouTube views in total while the same files ran on TikTok. YouTube does not
   test a late copy of footage bigger channels already posted, so the register now
   holds mid-size GTA 6 streamers and nothing older than a day goes up.
4. **Analyze.** `clipengine analyze` (`--extra gpu`).
5. **Judge.** Per new package in `engine/data/review/{id}/`: a 4x2 contact sheet of its
   8 stills (ffmpeg concat demuxer, `scale=640:360,tile=4x2`; drawtext crashes, leave
   it out), plus `meta.json` (streamer, clip title, views) and `transcript.txt`. Clip
   titles that do not sound like GTA usually are not. Write a verdict file per package
   (keep: category, three hooks, title, notes, in_s, out_s; reject: notes) and record
   it with `clipengine judge ID --file F`. Keep the three or four best by fit and views.
6. **New streamer?** No profile in `config/layouts.yaml`: measure cam and gameplay rect
   on a gridded still (`drawgrid=w=160:h=120`), add the profile like the existing ones,
   render to check, then PR.
7. **Render.** `clipengine render ID` (`--extra gpu`). On a failure read `check.json`,
   look at stills at the flagged times, then re-render with a written reason or drop
   the moment. At most three attempts per video.
8. **Check and preview.** Stills of each READY video: cam band, nothing foreign in the
   gameplay band, hook in the first 3 s, a clean ending. 720p preview
   (`scale=720:1280`, `h264_nvenc -b:v 4M`) into the session scratchpad; open each
   with Start-Process and send all with SendUserFile (`status: proactive`).
9. **Publish.** No question: `clipengine publish ID ...` (`--extra publish`) as a dry
   run, then with `--go` for every video that passed step 8, best first. Confirm every
   read-back line (YouTube private with publishAt, file and caption in
   `Unposted/YYYY-MM/` of the iCloud folder). If YouTube answers `invalid_grant`, the
   token is gone: start `engine/data/publish/yt_consent.py` (argument: the project's
   `context/` folder) hidden with `PYTHONUNBUFFERED=1`, give the owner the link from its
   log (it only completes on this PC; from the phone, the owner pastes back the final
   localhost address and you request it locally), wait for "token saved", then publish
   again.
10. **Close.** One short reply: what is booked (slot, short title, any visible flaw),
    that a "no" with the slot or title takes one off until its slot, what was rejected
    in one line, and, when fewer than three keepers came in, a register decision from
    the top of `clipengine suggest --since 72h`: the one or two you recommend adding
    (mid-size, clipped by many viewers, no adult creators), why, and what a yes changes,
    closed with one plain question ("Should I add X and Y to the register?"), never an
    open offer. A yes is `clipengine approve LOGIN`. Then stay open.
11. **On a no.** `clipengine cancel ID` (`--extra publish`) as a dry run, then with
    `--go`: the video goes private on YouTube with no slot (read back), its drop leaves
    the iCloud folder, the slot is free. A slot freed this way stays empty. Reply in one
    line. A no after the slot works the same and hides the video.

Clean up after yourself: previews and contact sheets stay in the scratchpad, nothing
new in tracked files except a deliberate PR.
