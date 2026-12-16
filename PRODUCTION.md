# Production board and sync rules

Two Claude workspaces make this series: **Claude app** (the "3D series" project) and **Claude Duet**.
Precious can start or continue any episode in either one. This repo is the only thing they share, so it must
always say what is happening. If it is not in the repo, the other side does not know it.

## Board
| Ep | Title | Status | Owner (workspace) | Where the work is | Updated |
|---|---|---|---|---|---|
| 01 | Your car just went off a bridge (v3) | **Posted on YouTube 16 Dec 2026. The benchmark.** | Claude app | `episodes/ep01v2`, `BENCHMARK.md` | 2026-12-16 |
| 02 | Earthquake 40 floors up | Old version (Kokoro voice, old look). Not up to benchmark | - | `episodes/ep02` | 2026-12-14 |
| 03 | Lost in the forest at night (old) | Superseded by Ep05. Weak voice (processed Kokoro) | - | `episodes/ep03` | 2026-12-14 |
| 04 | House fire, smoke in the hall | v1 rejected by Precious (below Ep01). Not posted | - | `episodes/ep04` | 2026-12-15 |
| 05 | Lost in the forest at night (new) | **Round 3: Take B cut (76.6 s), whistle palm + deer legs fixed, audio preview (full mix and no-bed mix) waiting on Precious's listen before the full render** | Claude Duet | `episodes/ep05-forest/` | 2026-12-16 |

Status words: Brief ready > Planning > Voice takes > Stills > Rendering > Review with Precious > Posted.

## Sync rules (both workspaces)
1. **Start of every session:** `git pull` on `main`, read `CLAUDE.md`, this board, the newest entry in `notes/working-notes.md`.
2. **Claim before you build.** Set Owner and Status on the board and get that change onto `main` straight away.
   An episode owned by the other workspace is not touched unless Precious says so here; if he moves it, change the Owner.
3. **One episode, one folder:** `episodes/epNN-<slug>/` holds BRIEF.md, PLAN.md, code, voice, POST.md.
   Shared engine changes (`engine3d/`, `studio/`, workflows) must stay backward compatible (opt-in flags), because the
   other side may be rendering with them.
4. **Land work on `main` often** (after the plan, after the voice, after stills, after the render). Use a branch and a PR
   if your environment requires it, and merge promptly; GitHub Actions only renders from `main`.
5. **End of every session:** update the board row, add a dated entry to `notes/working-notes.md`
   (what changed, what is next, which workspace), commit, push, merge.
6. **Decisions Precious makes in chat go into the repo the same session** (PLAN.md, the board, or working-notes),
   because the other workspace cannot read your chat.
7. **Keys only from environment variables or Actions secrets** (`GEMINI_API_KEY` / `GEMINI_API_KEY2`, `SPEECHIFY`,
   Freesound). Never commit a key. If a workspace has no key, run the job on Actions instead (voice-test.yml, render.yml).
8. **Never post to YouTube or call an episode final without Precious's OK.**
