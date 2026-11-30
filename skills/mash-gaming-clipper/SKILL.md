---
name: mash-gaming-clipper
description: Mash Gaming Clipper (Clipper Game Mash) - turns a gaming stream or gameplay video (GTA V/VI, Apex Legends, Fortnite, Valorant, Warzone, Minecraft, any game) into viral 9:16 gaming shorts for YouTube Shorts, TikTok and Instagram Reels - finds the viral moments (kills, clutches, chases, crashes, rage, funny reactions), frames facecam on top + gameplay below (or game-only / cam-only automatically), and puts captions in the band between camera and gameplay so they never cover the action. Use for "gaming clipper", "Mash Gaming Clipper", "clip my stream", "make gaming shorts", "GTA/Apex clips", or any gameplay video to short clips.
---

# Mash Gaming Clipper

> **First:** load `/mash-playbook` and follow its gates and rules. Reuse MASH Clipper's tools for download and
> transcription: `MC=~/.claude/skills/mash-clipper` (`$MC/scripts/fetch.sh`, `$MC/.venv/bin/python $MC/scripts/transcribe.py`).
> This skill only changes **how gaming moments are found, framed and captioned**. Read `references/gaming-format.md` before step 4.

`SKILL_DIR` = this folder. Project folder: `~/Movies/MASH Gaming Clipper/<title>/`. Python = `$MC/.venv/bin/python`.

## Fixed order (user rule)
1) download, then ASK how many clips · 2) PNG storyboard per clip showing facecam position, caption band with real captions, gameplay framing ⛔ · 3) very high quality viral render. Never use low-res scan copies.

## 1 · Source ⛔
Ask: YouTube/Twitch link, file path, or upload. Short video: `"$MC/scripts/fetch.sh" "<src>" "<project>"` → `source.mp4`.
**Long stream (over ~1.5 h): download only the first hour** (or the minutes the user names), in 1080p60 - never the
full stream, never a 144p scan copy: `"$SKILL_DIR/scripts/fetch_start.sh" "<link>" "<project>" 60` (run in background).
Then ASK how many clips they want ⛔.
Ask the game name (or read it from the title) - it sets the moment vocabulary in `references/viral-moments.md`.

## 2 · Transcribe
`$PY $MC/scripts/transcribe.py <project>/source.mp4` → `words.json`, `lines.txt`. Read `lines.txt` fully.

## 3 · Find the viral moments ⛔ (Claude collects them)
1. `$PY "$SKILL_DIR/scripts/find_highlights.py" "<project>"` → `highlights.txt` (rule detector from the
   ColinGPT9 GTA Clips Kitty plugin, MIT, in `engine/`, plus measured audio spikes: screams, explosions, gunfire).
2. Claude then reads `lines.txt` + the audio-spike list and adds its own picks using `references/viral-moments.md`
   (per-game: Apex squad wipes / third-party clutch, GTA police chase / ragdoll crash / RP bit, FPS 1v3 clutch, rage).
3. Pull 3 frames per candidate (`ffmpeg -ss T -frames:v 1`) and LOOK at them - confirm the action is on screen.
4. Each clip = **hook in the first 1.5s** (start ON the action or the reaction, never on menus/loading),
   build-up, payoff, reaction. 15-45s (sweet spot 20-35s). Rank the number of clips the user asked for (asked right after download), each with a one-line "why it's viral".
Write `<project>/clips.json` ([{"n","title","start","end","frames":[4 times],"why"}], exact word times from words.json),
detect the cam (step 4 `--detect`; check the box on a frame and widen it to the whole cam overlay, 1.86:1), pick `--gx`
so the facecam overlay is outside the gameplay crop, then:
`$PY "$SKILL_DIR/scripts/storyboard.py" "<project>" "<project>/clips.json" --cam x,y,w,h --gx N` → `storyboard/clipN.png`.
LOOK at them, send them with SendUserFile ⛔ - no render before the user says yes.

## 4 · Frame it (layout) ⛔
`$PY "$SKILL_DIR/scripts/layout.py" source.mp4 x.mp4 --detect` → `CAM x,y,w,h` | `CAM FULL` | `CAM NONE`.
- facecam overlay found → `--mode stack` (cam top, caption band, gameplay below).
- `FULL` (person only, just-chatting / IRL) → `--mode cam`.
- `NONE` (gameplay only) → `--mode game`.
Show the user one frame of the chosen layout (render 2s with `--ss/--to`, grab a frame) and get a yes before the
full render. If detection is off, ask them to say where the cam is, and pass `--cam x,y,w,h`.
Render each clip: `layout.py source.mp4 clipN_raw.mp4 --mode <m> --ss S --to E` (60fps, 1080x1920, CRF 17).

## 5 · Captions
`$PY "$SKILL_DIR/scripts/captions.py" "<project>/words.json" S E /tmp/cN.ass --y <CAPTION_CENTER_Y>` (ASS path without
spaces), then render with captions burned in one pass:
`$PY "$SKILL_DIR/scripts/layout.py" source.mp4 "<out>" --mode stack --cam x,y,w,h --gx N --ss S --to E --ass /tmp/cN.ass </dev/null`
→ finals to `~/Downloads/<title> - Exports/0N - <name>.mp4`. Check each duration = E-S and one frame per clip. Spec in
`references/gaming-format.md`: centre on the `CAPTION_CENTER_Y` that layout.py printed, 2-4 words per line,
max 2 lines, inside x 90-990. Never on the face, never on the gameplay crosshair/HUD, never in the bottom 280px.

## 6 · Polish, preview, final ⛔
Light gaming polish only (from `/mash-pro`): zoom-punch (1.0→1.12, 6 frames) on kill/crash peak, one shake on
impacts, freeze-frame + "WAIT FOR IT" only if the payoff needs it. Keep original game + mic audio (game ducked
-4 dB under voice if needed). 720p preview ⛔ → 4K/1080p60 final via `$MC/scripts/finalize.sh`. Run `/edit-qa`.

## 7 · Post kit (always, after the final)
For every final clip, write `<project>/post/<n> <name> - POST.txt` and make a cover, so the user can post straight away:
- **3 caption options**, best first: a hook line in English that teases the payoff without spoiling it
  (e.g. "He did NOT expect the cops in GTA 6"), max ~80 characters, no "clip lol" filler. Mark the recommended one.
- **3-5 hashtags**: game + moment + format (#gta6 #gta6clips #gaming #shorts), plus the streamer's name if the
  campaign allows. No hashtag stuffing.
- **Campaign line**: remind to add the campaign's disclosure (e.g. #ad) and to submit the link right after posting.
- **Best time to post** for a US audience (US evening = about 5:30-9:30 am IST) and which platforms fit.
- **Cover** `<n> <name> - COVER.png` (1080x1920): pull candidate frames at the payoff/reaction peak
  (`ffmpeg -ss T -frames:v 1`), LOOK at them and pick the most expressive face or biggest action, sharp, not
  mid-blur. Add 2-4 big words of title text in the top safe area (never on the face or the action), same font as the
  captions. Show the cover + the recommended caption to the user ⛔ before calling the clip done.
