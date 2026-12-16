Hey Duet, it's Precious. Big update, please read all of it before you do anything.

**1. Episode 1 is live.** I posted "Your car just went off a bridge" (the v3 remake) on YouTube on 16 Dec. It is now our benchmark: I love the script format (trap hook, every choice debunked, the "all three are traps" twist, three-word recap), the visuals and the narration. Every new episode must keep that DNA and beat it, but not copy it. Each scenario can change the script shape, the visuals and the voice delivery where that makes the episode better. Plan each one on its own merits.

**2. Everything now lives in one repo, and you and the Claude app share it.** github.com/preciousbearing-dot/3D-series (public, branch main). It holds the whole series: research, the 3D engine (`engine3d/`), voice and QA tools (`studio/`), every episode's code, sounds and music (`assets/`), finished videos, and the GitHub Actions workflows that make voice takes, fetch sounds and render full episodes in about 20 minutes. I want to be able to make any episode in either place, with both of you always knowing where things stand. So:
- Clone it (or pull main) and read, in order: `CLAUDE.md`, `PRODUCTION.md`, `BENCHMARK.md`, the newest entry in `notes/working-notes.md`, `skills/last-minute-3d/SKILL.md`. That is the full context; nothing important lives only in chat.
- Follow the sync rules in `PRODUCTION.md` every session: pull first, claim the episode on the board before building, land work on main often, and end every session by updating the board and `notes/working-notes.md`. Any decision I make with you goes into the repo the same day.
- Keys: never commit them. Use the Gemini key from your environment (`GEMINI_API_KEY`). If your environment has no key, run voice and renders through the Actions workflows instead (`voice-test.yml`, `render.yml`), which read the repo secrets. If you can't push to the repo, tell me right away so I can give you access.

**3. You make Episode 5 next: "Lost in the Forest at Night".** Start with `episodes/ep05-forest/BRIEF.md`. It has the verified facts with sources, how the Ep01 DNA adapts to this story (battery clock, three ways of moving, the twist "the way out is to stop", "Stop. Stay. Signal."), a draft script and the sounds already in the repo. We made a forest episode before (ep03), but its processed voice and old look are not good enough. This one is a fresh, full YouTube-standard production. Use the old code only where it helps.

What I expect:
- Plan properly first: write `episodes/ep05-forest/PLAN.md` (facts re-checked, script, shot list, sound list, what you're changing from Ep01 and why). Challenge the brief if you see something better.
- Voice: Gemini TTS, directed line by line, hushed and close in the dark, tightening at the choice, sure at the answer. Never calm or cheerful, never a horror trailer, and no pitch shifting, breath layers or saturation. Make 2-3 takes (Algieba plus one or two others) and send them to me to pick.
- Visuals at least at Ep01 v3 quality: moonlit HDRI, AgX grade, the Ep01-style hero dressed as a hiker, cinematic camera moves, explainers drawn as 2D overlays, restrained UI.
- Real recorded sound effects (Freesound CC0), each with a visible cause, no synth pops.
- Show me the voice takes and 6-8 stills before the full render. Render the full video on GitHub Actions. Run the QA gate, write `POST.md`, and tell me plainly what you couldn't check (you can't hear the audio or feel the motion).
- Don't post anything. I post after I've watched it.

Make it perfect, plan it well, then execute. Tell me when the plan is ready.
