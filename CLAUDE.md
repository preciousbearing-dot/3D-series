# READ THIS FIRST (any new Claude session)

This repo is the single source of truth for **The Last Minute**, Precious's 3D survival Shorts series for YouTube.
A new chat has no memory of earlier chats, so everything needed to continue lives here. Read `README.md`,
`PRODUCTION.md` (who is making what, sync rules), `BENCHMARK.md` (Episode 1 v3, posted 16 Dec 2026: the floor every
episode must beat), `HANDOFF.md`, the newest entry in `notes/working-notes.md`, then `skills/last-minute-3d/SKILL.md`.
Two workspaces share this repo: the Claude app project "3D series" and Claude Duet. Follow PRODUCTION.md so both stay in sync.

## Mission
Produce and post these videos on YouTube, and keep raising the quality from what episodes 1 to 3 showed.
Precious also runs the YouTube channel Thesis; its QA gate (`skills/thesis-video-studio`) applies here too.

## Rules for working with Precious
- Premium quality always. Challenge weak ideas; suggest cheaper or better options.
- Keep reports short. Handle small decisions without asking; ask only when a wrong guess is expensive.
- He dictates by voice: transcripts contain wrong words ("Cloud" = Claude, "specify" = Speechify). Work out the meant word silently.
- Free or low-cost tooling unless he decides otherwise.
- Be honest about limits: Claude cannot hear audio or feel motion. Gemini (`studio/qa.py`) listens and watches as a second opinion; Precious has the final ear.
- No pitch shifting, breath layers or saturation on any narrator voice (that is what broke episode 3's voice).
- At the end of every work session: add an entry to `notes/working-notes.md` (what changed, what is next), commit and push. Never leave decisions only in chat.

## Where work runs
- Claude's cloud sandbox: voice takes, Gemini QA, stills, short test clips (4 CPU cores, no GPU, software GL).
- GitHub Actions (public repo, free minutes): full renders that run unattended.
- Precious's laptop: a local clone with Claude Code; a real GPU renders far faster.
Rebuildable output goes to `work/` (git-ignored). Finished videos go to `videos/`.

## Keys
Environment variables only, never committed: `GEMINI_API_KEY2` in Claude's sandbox (use only this one there),
`GEMINI_API_KEY` elsewhere, `SPEECHIFY` for Speechify. GitHub Actions reads them from repo secrets.
