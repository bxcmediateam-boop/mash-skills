# MASH Skills: Claude Code skills for video editing

Free Claude Code skills that turn Claude into a video editor for creators. Made by Sahil Sharma.

| Skill | What it does |
|---|---|
| `mash-clipper` | Turns any long video (YouTube link or file) into 1 to 5 story-shaped vertical clips, then edits them in a trending style, step by step with approvals |
| `mash-dna` | Upload any reel or edit and get its "DNA" (pacing, cuts, captions, palette, beat sync), saved as a preset and rebuilt on your own footage |
| `mash-gaming-clipper` | Clips gaming streams into vertical shorts with facecam, captions and gameplay layout |

## Install
Copy the folders in `skills/` into `~/.claude/skills/` and restart Claude Code. Then type `/mash-clipper`, `/mash-dna` or `/mash-gaming-clipper`.

The editing steps use [HyperFrames](https://github.com/heygen-com/hyperframes) and FFmpeg. Some advanced styles also use a separate effects pack that is not included in this repo.

## Community
- Instagram: [@ai.sahill](https://instagram.com/ai.sahill), where I share the reels showing these skills
- Free community and full kit: [Mash AI Lab on Skool](https://www.skool.com/mash-edit-lab-6780)

## License
MIT for my own code. `skills/mash-dna/references/shotcraft` comes from [video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft) under Apache-2.0 (its LICENSE file is kept).
