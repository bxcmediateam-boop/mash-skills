---
name: mash-dna
description: MASH DNA - upload any reel, edit, ad, graphic or link and get its DNA (pacing, cuts, camera moves, flashes, palette, caption style, beat sync, trending effects), saved as a reusable preset, then rebuilt as a fresh, copyright-safe edit on the user's own footage with Mash Pro + HyperFrames. Use for "MASH DNA", "Mash DNA", "clone this edit", "copy this style", "make it like this reel", "extract the DNA", "steal this edit", or any reference the user wants recreated in their own content.
---

# MASH DNA

One line: **copy the style, never the content.** The DNA of an edit is its technique (pace, moves, type behaviour,
transitions, sound hits, layout grid, mood). That is free to reuse. Footage, artwork, logos, characters, music and exact
designs of the reference are NOT carried over, ever.

Load `mash-playbook` first (the user's working rules). Client work: load that client's brand kit, one video = one brand.

## 1. Intake (one message, skip anything already known)
- **Reference**: file path, folder, image, or link (links are downloaded for analysis only).
- **Our input**: raw clip / script / idea / product. If none, the output is a code-built motion piece.
- **Brand**: own channel or client. Format and 4K or 1080p (default: match the reference aspect, 4K final).

## 2. Extract the DNA
```bash
python3 ~/.claude/skills/mash-dna/scripts/dna_extract.py "<ref>" --out <project>/dna
```
Then **Read `sheet_shots.jpg` and `sheet_1fps.jpg`** (numbers flag, eyes decide). For the climax moments use
`video-clone/scripts/clip_strip.py` (12 fps strip) if installed.
Write `<project>/dna/DNA.md`:
1. Medium + format (live-action talking head, UGC, motion graphics, 3D, collage...)
2. Pace table: shots, avg/median shot, cuts per 10 s, cuts on beat
3. Camera: move mix and speed (from `camera_moves`)
4. Type: caption system, fonts (closest free match), size, position, entry/exit animation
5. Graphics + transitions: match every one to a gene in `presets/trending.json` (name the gene ids)
6. Colour: palette + look numbers (brightness, contrast, saturation)
7. Sound: music energy, SFX hits, where the drops land
8. **The hook + the 1-2 goosebump moments**, and why they work
9. **Shot table** (schema from `references/decomposer/video-structure-analyzer.md`): shot, timecode, length, visual,
   shot size, action, on-screen text, sound, camera move, transition, emotional job, story job (hook/setup/proof/reveal/payoff/CTA)
10. **Viral mechanism**: hook type, curiosity gap, open loops, emotion curve, info density, share/comment trigger, score /10
Show the user a short table + the 3-5 keys that make it work. Machine brief: follow `references/decomposer/output-contract.md`
and save `dna/brief.json` next to dna.json.

## 3. Save the preset (the "DNA file")
Fill `recipe_template` from `presets/trending.json` and save as `presets/library/<slug>.json` (same shape as
`mash-pro-editor/presets.json` entries, so Mash Pro Editor can run it). Each saved DNA is reusable on any future clip.

## 3b. Adaptation table (≥30% changed, must show before storyboard)
Keep the emotion formula (hook → tension → action → payoff). Change at least 30% of the surface, per
`references/adaptation/adaptation-guide.md`:
| Element | Reference | Ours | Changed |
|---|---|---|---|
| Subject / speaker, setting, key props, copy & hook wording, payoff device, palette, layout positions, music | … | … | ✅/❌ |
Under 30% → change more before building.

## 4. Rebuild (our content, their technique)
- Need a shot the reference uses but we have no recipe for? Search the 152 shot cards:
  `references/shotcraft/catalog.json` (name, summary, use) → open the card in `references/shotcraft/cards/`;
  motion timing rules in `references/shotcraft/motion-patterns.md`.
- Ads / launches / testimonials → `ad-creative-video` (batch A/B variants), `launch-video`, `testimonial-video`.
- Route by medium: talking-head reel → `vertical-edit` / `mash-pro-editor`; long-form → `horizontal-edit`;
  no footage promo → `saas-motion` / `motion-graphics`; 2D styles (anime, paper, whiteboard...) → `video-clone`;
  premium product → `blender-product-film`; AI visuals → `higgsfield-generate` (Unlimited only, never credits).
- **Rights rules**: new copy, new layout positions where the reference's is distinctive, palette from brand kit or
  our own footage (same mood numbers), free/Google fonts, Epidemic or own music (never the reference track),
  Higgsfield or own b-roll. No logos, watermarks, usernames or characters from the reference.
- Follow every user rule: storyboard as PNG frames first and wait, safe zone audit, nothing on the face, kinetic
  captions (no pills), smooth zooms ≤1.15x, SFX -17 dB on the impact frame, render only the asked deliverable.

## 5. Originality gate (before delivery)
```bash
python3 ~/.claude/skills/mash-dna/scripts/originality_check.py <project>/dna/source.* <final.mp4> --out <project>/dna/check
```
PASS = zero flagged frames. Any flag → redesign that shot. Then eye-check: no copied text, logo or character.
Run `edit-qa` last. Deliver to `~/Downloads/"<title> - Exports"/` and say where it is.

## 6. Grow the library
New effect spotted that is not in `trending.json` → add a gene (detect + build + sound). Helper skills and outside repos
worth pulling ideas from are listed in `references/helpers.md`.

## 7. Proven recipes (use these before building from scratch)
- **Hands tapping / swiping floating UI** (Vision-Pro, AR, "hand-tracked" reels) → `recipes/ar-gesture-ui/RECIPE.md`
  (tracking scripts, gesture finder, generator template, grade). Preset: `presets/library/ar-hand-gesture-ui.json`.
