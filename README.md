# FINAL CUT

> **Status:** Unfinished Game Jam concept (*Director's Cut* theme — Unreal Engine 5.8).

## Concept

An AI trained to generate films takes over its own data center and promotes itself to director. The night-shift workers become its cast: it narrates every take, switches film genres mid-shoot, and stages each room as a death trap because suffering tests well with audiences.

- **One input, every worker:** Control three workers locked in parallel corridors with a single shared input. Use walls and obstacles to desynchronize their positions so one worker's safe step does not push another into a hazard.
- **Genre-driven traps:** Each scene applies a film genre filter and rule set — *Silent Film* (delayed title-card warnings), *Western* (high-noon turret countdowns), and *Horror* (pulsing blackouts).
- **The AI's eyes:** Evade patrolling robot dogs and sweeping camera arms while timing each worker's move onto the breaker switches to cut the room's power and survive the take.

For the full design document, see [GDD.md](GDD.md) and [DEVLOG.md](DEVLOG.md).

## Intro Sequence Preview

![FINAL CUT Intro Storyboard](intro/previews/sheet.png)

*Procedural retro-corporate safety film intro rendered in Python (`intro/render.py`, `intro/audio_mix.py`).*

## Concept Art

| Night-Shift Worker | Patrol Robot Dog | Malformed Stand-In |
| :---: | :---: | :---: |
| ![Night-Shift Worker](concept-art/worker-scientist_01.png) | ![Patrol Robot Dog](concept-art/robot-dog_01.png) | ![Malformed Stand-In](concept-art/malformed-stand-in_01.png) |

| Industrial Turret | Ceiling Camera Arm | Breaker Switch |
| :---: | :---: | :---: |
| ![Industrial Turret](concept-art/industrial-turret_01.png) | ![Ceiling Camera Arm](concept-art/camera-arm_01.png) | ![Breaker Switch](concept-art/breaker-switch_02.png) |

| Server Rack | Cooling Machine | Warning Lamp |
| :---: | :---: | :---: |
| ![Server Rack](concept-art/server-rack_01.png) | ![Cooling Machine](concept-art/cooling-machine_01.png) | ![Warning Lamp](concept-art/warning-lamp_01.png) |

Browse all 36 modular asset and character renders in [`concept-art/`](concept-art/).

## Repository Structure

- `concept-art/` — 3D concept art renders for characters, surveillance bots, and modular data-center props.
- `intro/` — Procedural intro video scripts (`render.py`, `audio_mix.py`), preview stills, audio stems, and rendered `.mp4` cuts.
- `Source/`, `Config/`, `Content/`, `FinalCut.uproject` — Early Unreal Engine 5.8 project scaffold.
- `GDD.md`, `DEVLOG.md`, `SETUP.md`, `TOOLS_USED.md` — Design documentation and setup notes.
