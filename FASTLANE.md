# Fast lane: a topical episode in about 24 hours

Why (Precious, 17 Dec, from Danny Why's video): YouTube sends more people to a danger people are searching for this
week, and the first videos on a rising topic get the most. A normal episode takes 2 to 3 days. The fast lane cuts
waiting, not quality: every rule in PRODUCTION.md (9-20) still holds, and Precious still says yes before the render.

## When to use it
The topic radar (`results/radar/<date>.md`, "Fast lane" section) or the news shows a danger rising now, with a window
of days, not weeks: a storm on the way, a heatwave, a viral incident, a new film or game about a disaster.
Evergreen topics go down the normal lane.

## What is reused, not rebuilt
| Part | Reuse | Where |
|---|---|---|
| Hero | Ep06 hero (sleeve cuff, hands, feet planted), new clothes and colours only | `episodes/ep06-ice/hero6.py`, `engine3d/hands.py`, `engine3d/limb.py` |
| Set | The nearest built set, re-dressed (snow > rain, day > dusk): city river + bridge (Ep01), forest (Ep05), lake and ice (Ep06), office tower (Ep02) | each episode folder |
| UI | Ep06 UI: clock or danger bar, A/B/C freeze with 3-2-1, captions off the face | `episodes/ep06-ice/ui6.py`, `engine3d/frame_rules.py` |
| Voice | Algieba, Ep01 direction, one take (no voice shortlist). Retake only lines Gemini flags | `studio/tts.py`, `voice-test.yml` |
| Sound | Only verified or cleared library sounds; no new fetch unless a cue has none | `assets/sfx/screen.json`, `episodes/ep05-forest/audio5.py` |
| Cover | `T0` cover shot pattern, checked with `frame_check.py look` | ep05 `shots.py` `thumb()`, `episodes/ep06-ice/cover.py` |
| Posting | `POST.md` from the template: search line first (rule 18), upload Private (rule 19) | `tools/new_episode.py` |

## Timeline (hours from the go)
| Hour | Step | Gate |
|---|---|---|
| 0-2 | `python3 tools/new_episode.py <slug> "<title>"`; facts from 2-3 official sources; script at about 140 words; claim on the board | Precious OKs the script in chat (one message: title, 3 choices, answer) |
| 2-4 | One Algieba take on Actions, `qa.py voice`, `voice-build.yml` | none |
| 4-10 | Re-dress set and hero, 8-10 shots on word times, stills, self-review (rule 14), `frame_check.py look` + `captions` | |
| 10-12 | Mix (three exports), `listen.yml` | **Preview gate**: stills + mixes + Gemini notes in one message |
| 12-16 | Render on Actions (16 chunks, about 40 min), `watch.yml` | |
| 16-24 | Fixes with `"reuse"` + `"only"`, POST.md, Precious uploads Private, then Public after Checks | Precious posts |

## Cuts allowed only in the fast lane
- One voice take instead of a 2-3 voice shortlist (Algieba is the proven voice).
- No new character, prop rig or set built from scratch; a new prop only if it is one primitive or an existing model.
- 8-10 shots instead of 10-12.

## Never cut
Sources for every claim, self-review, the preview gate, the sound checks, captions off the face, the bright opening,
Precious's yes before the render, and never copying another channel's title or thumbnail.
