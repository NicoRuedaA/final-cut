# Workstation Setup — Epic MegaJam (agentic studio)

Deadline: **November 15, 5:59 PM PST**. Install in the order below; section 1 and 2 block everything else.

Legend: **[REQ]** required · **[OPT]** optional · **[WIN]** Windows only

## 1. Engine and compiler

- [ ] **[REQ] Epic Games Launcher + Unreal Engine 5.8** (or UEFN if you build for Fortnite)
- [ ] **[REQ] C++ toolchain**
  - macOS: Xcode (full app, not only the command line tools), then open it once to accept the license
  - Windows: Visual Studio 2022 with the "Game development with C++" workload
- [ ] **[REQ] Unreal MCP** so agents can drive the editor. Follow the "Get ready" section of the jam page; the exact setup for 5.8 is not verified in this document.
- [ ] **[OPT][WIN] NvRTX** (NVIDIA's Unreal branch), only if you compete for the NVIDIA RTX Award. Needs an NVIDIA RTX GPU, so it is not an option on a Mac.

## 2. Agents and coding tools

- [ ] **[REQ] Claude Code** (CLI or desktop app), signed in with your Claude subscription
- [ ] **[REQ] Node.js LTS** — most MCP servers run with `npx`
- [ ] **[REQ] Python 3.11+ and `uv`** — the rest of the MCP servers run with `uvx`
- [ ] **[REQ] Git + Git LFS** — for the studio config (agents, skills, docs)
- [ ] **[REQ] Codex CLI**, signed in (`codex login`) — generates the concept images. Check that `codex features list` shows `image_generation` as `true`.
- [ ] **[OPT] Cursor** — second coding lane, uses the $50 SpaceXSI credit
- [ ] **[REQ] opencode**, configured with the DeepSeek provider — the studio's tool for running DeepSeek on cheap bulk text tasks

## 3. Version control for the Unreal project

- [ ] **[REQ] Diversion desktop client** — binary assets are too heavy for plain Git. Sign up at https://app.diversion.dev/ with code `MEGAJAM26`.

## 4. Art and animation

- [ ] **[REQ] Blender** — clean up, rescale and re-export generated meshes before importing into Unreal
- [ ] **[OPT] Rokoko Studio** — mocap, one free month of Basic
- [ ] **[OPT][WIN] iClone PERSONAL** (Reallusion) — character animation, 30 exports. Windows only as far as I know; confirm on the Reallusion download page.
- [ ] **[OPT] Audacity** — trim and convert audio to WAV for Unreal

Nothing to install for these, they are web apps or APIs: Hyper3D Rodin, Tripo, Meshy, PBRgen, fal, WeLoveIndies.

## 5. Accounts and credits to claim

No installation, but several expire before the jam ends.

| Service | What you get | Claim by | Notes |
|---|---|---|---|
| SpaceXSI (Cursor + Grok) | $50 | Nov 15 | Lasts 7 days after claiming. cursor.com/redeem/event/epic-games-megajam-8vq4uy |
| Hyper3D Rodin | Business plan, 208 credits | Nov 16 | Code `MEGAJAM2026`, benefits end Nov 20. Using it qualifies for the $10,000 pool. |
| Tripo | 3,000 credits, 7 days Pro | Nov 16 | Get the code at worlds.tripo3d.ai/epicaimegajam2026promotion |
| Meshy | 1 month Pro, 1,000 credits | Nov 17 | New account, credit card required, auto-renews: cancel after the jam |
| PBRgen | Free access and credits | Valid until Nov 15 | Registered jammers only |
| Diversion | 1 month | Nov 22 | Code `MEGAJAM26` |
| Anthropic API | $25 | Nov 27 | platform.claude.com, lasts 90 days |
| fal | $30 | Nov 30 | Code `EPIC-JAM-ENTER-FAL`, select your personal account |
| Rokoko | 1 month Basic | — | Register at rokoko.com/mocap/epic-megajam, voucher arrives by email |
| WeLoveIndies | Free sound and music | — | Non-commercial use only. weloveindies.com/en/epicmegajam |

## 6. API keys the agents need

Store them as environment variables, never inside the repository.

- [ ] `ANTHROPIC_API_KEY` (only for batch scripts; Claude Code uses the subscription)
- [ ] `FAL_KEY`
- [ ] `MESHY_API_KEY`
- [ ] `TRIPO_API_KEY`
- [ ] `HYPER3D_API_KEY` (Rodin)
- [ ] `DEEPSEEK_API_KEY`

The variable names are a convention for this studio; each provider's own SDK may expect a different name.

## 7. Final check

- [ ] Unreal opens a blank C++ project and compiles it
- [ ] Claude Code lists the Unreal MCP server as connected and can read the open level
- [ ] One generated mesh goes end to end: Rodin → Blender → Unreal
- [ ] A first commit reaches Diversion
- [ ] `TOOLS_USED.md` exists in the project; every tool used gets logged there for the submission form
