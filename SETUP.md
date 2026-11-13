# Workstation Setup — Epic MegaJam (agentic studio)

Deadline: **November 15, 5:59 PM PST**. Install in the order below; sections 1 and 2 block everything else.

Legend: **[REQ]** required · **[OPT]** optional · **[SKIP]** not available on this machine

**Target machine, verified 2026-11-13:** Omarchy 4.5.0 (Arch-based, rolling), kernel 7.2.15, Hyprland on Wayland.
AMD Ryzen 5 7600X (6C/12T), 30 GB RAM, NVIDIA RTX 4060 8 GB (`nvidia-open-dkms` 615.78.08) + Radeon 610M iGPU.
Root filesystem has **52 GB free of 700 GB** — this is the binding constraint, see §1.

> macOS and Windows instructions are gone. This document now describes Linux only, because the Epic Games
> Launcher does not exist on Linux and every install path below reflects that.

## 1. Engine and compiler

The Epic Games Launcher is not available on Linux. You download a prebuilt zip or compile from source; both
need an Epic account.

- [ ] **[REQ] Disk space for the engine.** Unreal needs roughly **63 GB installed** as a prebuilt binary and
      **190 GB+** as a source build. Root has 52 GB free, so the engine cannot live in `/opt` or `$HOME`.
      Use a drive with room:

      | Mount | Free | Verdict |
      |---|---|---|
      | `/mnt/cold` | 411 GB | best fit |
      | `/mnt/active` | 361 GB | good, it is NVMe |
      | `/mnt/media` | 137 GB | tight but works for a binary install |
      | `/` (root, `/home`) | 52 GB | **does not fit** |

      Prefer `/mnt/active` for load speed. Verify the mount survives a reboot (it is in `fstab`) before
      starting a multi-hour install.

- [ ] **[REQ] Epic account + GitHub link** — log in at unrealengine.com, then link your GitHub account so you
      are invited to the private `EpicGames/UnrealEngine` repo. Required even for the prebuilt zip download page.

- [x] **[REQ] Unreal Engine 5.8 — installed.** Prebuilt binary at `/mnt/cold/UnrealEngine/UE_5.8`,
      version **5.8.4**, changelist `58902052`, branch `++UE5+Release-5.8`, 73 GB on disk. It came from
      `Linux_Unreal_Engine_5.8.4.zip` (37.08 GB) on the authenticated
      https://www.unrealengine.com/en-US/linux page. The zip was deleted after extraction; only the
      installed tree remains.

      The engine is registered in `~/.config/Epic/UnrealEngine/Install.ini`, so the Project Browser and
      UnrealBuildTool find it without any environment variable:

      ```ini
      [Installations]
      UE_5.8=/mnt/cold/UnrealEngine/UE_5.8
      ```

      `ln -sfn /mnt/cold/UnrealEngine/UE_5.8` to a stable path such as `/opt/unreal-engine` if another tool
      expects one, but nothing in this repo needs it — `UE_ROOT` covers it.

      A source build is only needed for consoles or NvRTX. For a jam it is not worth the five hours.

- [x] **[REQ] C++ toolchain.** Unreal ships its own clang 20.1.8 at
      `Engine/Extras/ThirdPartyNotUE/SDKs/HostLinux/Linux_x64/v26_clang-20.1.8-rockylinux8`, and
      UnrealBuildTool uses it automatically. The system clang 23 is **not** used for engine or project code,
      so leave it alone. `cmake`, `ninja`, `lld` and `llvm` are already present.

      UnrealBuildTool needs a .NET SDK, and this machine has no passwordless sudo, so the SDK lives in the
      user's home instead of a pacman package:

      ```bash
      curl -sSL https://dot.net/v1/dotnet-install.sh -o /tmp/dotnet-install.sh
      bash /tmp/dotnet-install.sh --channel 10.0 --install-dir "$HOME/.dotnet"
      ```

      Unreal's `SetupEnvironment.sh` prefers the SDK bundled inside the engine
      (`Engine/Binaries/ThirdParty/DotNet/10.0/linux-x64`) and only falls back to `$PATH`, so the install
      above is a convenience for standalone `dotnet` work, not a hard requirement for building.

- [ ] **[REQ] Vulkan + NVIDIA runtime.** Already satisfied: `nvidia-utils` 615.78.08,
      `vulkan-icd-loader`, `libglvnd`, `lib32-nvidia-utils`, `lib32-vulkan-icd-loader`. `vulkaninfo` reports
      the RTX 4060 under the NVIDIA driver. Your Hyprland config already sets `LIBVA_DRIVER_NAME=nvidia` and
      `__GLX_VENDOR_LIBRARY_NAME=nvidia`, so Unreal will pick the discrete GPU over the iGPU.

      Watch VRAM: **8 GB is at the low end** for UE5 with Lumen and Nanite. Expect to run scenes lean, and keep
      the editor off the iGPU.

- [ ] **[REQ] Unreal MCP.** UE 5.8 ships it — there is no third-party plugin to install and the old "Get ready"
      step from the jam page is obsolete for this version. Inside the editor:
      1. `Edit > Plugins` → enable **Unreal MCP** (pulls in Toolset Registry), **All Toolsets**, and
         **Editor Toolset**. Restart.
      2. `Edit > Editor Preferences > Agentic Workflows > Model Context Protocol` → enable **Auto Start Server**.
         It binds `http://127.0.0.1:8000/mcp`.
      3. In the console: `ModelContextProtocol.GenerateClientConfig ClaudeCode` (also `Cursor`, `VSCode`,
         `Gemini`, `Codex`, or `All`).
      4. Launch your agent from the project root, not from `$HOME`.

      Two Linux notes: the server has no authentication and is localhost-only, so do not widen the origin
      allow-list; and if you keep another process on port 8000, change the MCP port rather than fighting it.

- [ ] **[SKIP] NvRTX** — the RTX Award branch. Technically available on Linux as a source build, but it means
      compiling a second engine (~190 GB, several hours) for 8 GB of VRAM. Not worth it in a 48 h jam unless
      the award is the actual goal.

## 2. Agents and coding tools

Everything in this section is already installed and working on this machine. Kept here as the reproduction
recipe for another Linux box.

- [x] **[REQ] Claude Code** — v2.1.323, installed through mise (`~/.local/share/mise/command-wrappers/claude`).
- [x] **[REQ] Node.js** — v26.13.1 via mise. Most MCP servers run with `npx`.
- [x] **[REQ] Python + uv** — Python 3.14.8, `uv` 0.13.8 via mise; `uvx` works, so the `uvx`-based MCP servers run.
- [x] **[REQ] Git** — 2.56.0, plus `git-lfs` 3.7.1 installed system-wide (not yet enabled in the repo).
- [x] **[REQ] Codex CLI** — 0.168.0. `codex features list` reports `image_generation` as `true`, so concept
      image generation is available. Sign in with `codex login` if the session ever expires.
- [x] **[REQ] opencode** — v2.2.7, configured at `~/.config/opencode/opencode.json` with the **OpenDesign**
      OpenAI-compatible provider (`https://amr-link.open-design.ai/v1`) and 14 models, including the DeepSeek
      V4.1 family. The API key lives in `~/.config/opencode/opendesign.key` (mode 600), never in the JSON.
      This replaces the "DeepSeek provider" step: DeepSeek is reached *through* OpenDesign, so no separate
      `DEEPSEEK_API_KEY` is needed for bulk text.
- [ ] **[OPT] Cursor** — second coding lane, uses the $50 SpaceXSI credit. No Linux blocker; there is no rush
      to install it.

## 3. Version control for the Unreal project

Binary assets are too heavy for plain Git and the jam setup has no LFS, so Diversion handles the `.uproject`
and `Content/`.

- [ ] **[REQ] Diversion** — the desktop app now runs on Linux natively (released Oct 2026). Pick one:
      - **CLI only (fastest on Arch):**
        ```bash
        curl -sL https://get.diversion.dev/unix | bash
        export PATH="$HOME/.diversion/bin:$PATH"
        dv version
        ```
      - **AppImage** from https://app.diversion.dev/welcome, then `chmod +x` and run it. `fuse2` is already
        installed, so it will launch.
      - **`.deb`** is for Ubuntu/Debian only — do not use it here.

      Sign up at https://app.diversion.dev/ with code `MEGAJAM26`, then `dv login` once by hand; the session
      is reused afterwards and agents can commit without re-authenticating.

- [ ] **[OPT] Git LFS** — installed but deliberately not enabled for the jam (see `.gitignore` footer).
      Revisit only if the repo grows past a few hundred MB before Diversion is adopted.

## 4. Art and animation

- [x] **[REQ] Blender** — installed at `/usr/bin/blender`. Clean up, rescale and re-export generated meshes
      before importing into Unreal.
- [ ] **[REQ] Audacity** — **missing**. Install it:

      ```bash
      sudo pacman -S --needed audacity
      ```

      Trim and convert audio to WAV for Unreal. `ffmpeg` is already installed if you prefer the command line.

- [x] **[OPT] OBS Studio** — installed. Useful for a playtest capture and for the submission trailer.
- [ ] **[OPT] Rokoko Studio** — mocap, one free month of Basic. Web app; no package needed.
- [ ] **[SKIP] iClone PERSONAL** (Reallusion) — Windows only. Not available on this machine.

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

Store them as environment variables or in a mode-600 file outside the repository. On this machine none are
set yet — the list below is what is still missing.

- [ ] `ANTHROPIC_API_KEY` (only for batch scripts; Claude Code uses the subscription)
- [ ] `FAL_KEY`
- [ ] `MESHY_API_KEY`
- [ ] `TRIPO_API_KEY`
- [ ] `HYPER3D_API_KEY` (Rodin)
- [ ] `DEEPSEEK_API_KEY` — only if you call DeepSeek directly. Through opencode it is **not needed**; OpenDesign
      already supplies it via `~/.config/opencode/opendesign.key`.

Set them for Hyprland sessions in `~/.config/hypr/envs.conf` or a sourced secrets file, so GUI launches inherit
them too. The variable names are a convention for this studio; each provider's own SDK may expect a different
name.

## 7. Running the engine without a window

The jam is agent-driven, so the editor must work while nobody is looking at a screen. `tools/ue.sh` wraps
every headless path; each command below runs with no display at all (`DISPLAY` and `WAYLAND_DISPLAY` unset,
`-nullrhi`, `-nosound`).

```bash
./tools/ue.sh info                        # engine + project + toolchain status
./tools/ue.sh build-editor                # compile C++ into the editor target
./tools/ue.sh build-game                  # compile the standalone game target
./tools/ue.sh python Scripts/probe.py     # run Python inside the engine, headless
./tools/ue.sh cmd ResavePackages          # run any engine commandlet
./tools/ue.sh cook Linux                  # cook, stage, pak and archive to Build/Linux
./tools/ue.sh run                         # launch the built game binary headless
./tools/ue.sh logs                        # tail the newest project log
./tools/ue.sh editor                      # the GUI editor, only when a human is present
```

What was verified end to end on this machine:

| Capability | Evidence |
|---|---|
| Compile editor target | `Result: Succeeded`, 5 actions, 24 s |
| Compile game target | `Result: Succeeded`, 43 s, 285 MB binary |
| Python inside the engine | returns engine version, project dir, asset lists as JSON |
| Create and load a level | `L_DataCenter` created, reloaded, world name matches |
| Cook + stage + pak | 1.1 GB in `Build/Linux`, 11 MB pak, zero `Error:` lines |
| Run the packaged build | `Engine is initialized`, exits 0 |
| Run with no display at all | same results with `DISPLAY` and `WAYLAND_DISPLAY` unset |

Two things that bite on this distro and are already fixed:

- **`~/.local/bin/env` shadowed GNU `env`.** A weak shell script with that name sat earlier in `PATH` than
  `/usr/bin/env`, so every `env FOO=bar command` silently ran nothing. Unreal's AutomationTool uses `env`
  to launch subprocesses, so `cook` failed at the staging step with a `Win32Exception ... Permission denied`.
  Renamed to `env.broken-shim`; do not restore it.
- **First cook populates the Zen store.** It looks frozen for several minutes while the asset registry and
  shader caches are built. Do not kill it. A cold cook of an almost empty project still takes ~9 minutes.

### Launching the GUI editor on Wayland

Unreal 5.8 runs on Wayland but prefers X11 for some editor panels. If you get a blank window, a crash on
start or broken input:

```bash
SDL_VIDEODRIVER=x11 /mnt/cold/UnrealEngine/UE_5.8/Engine/Binaries/Linux/UnrealEditor
```

Keep the discrete GPU selected (`prime-run` is not installed; this box is NVIDIA-primary, not PRIME offload).
First launch is slow — shader compilation and DDC population can take 10+ minutes and looks like a hang.

### Editor language server

`compile_commands.json` is generated by UBT and symlinked into the project root for `clangd`:

```bash
./tools/ue.sh build-editor -Mode=GenerateClangDatabase
```

The file is git-ignored because it contains absolute paths. Regenerate it after changing module
dependencies. `clangd` and `nvim` are installed; `gdb` is available for the editor and game binaries.

## 8. Final check

- [x] Unreal Engine 5.8.4 installed at `/mnt/cold/UnrealEngine/UE_5.8` and registered in `Install.ini`
- [x] The project compiles both targets and opens headless with no display
- [x] A level was created, saved, reloaded and cooked into a pak
- [ ] Claude Code lists the Unreal MCP server as connected and can read the open level
      (`/mcp` inside Claude Code should show `unreal-mcp` connected) — the editor must be running for this
- [ ] One generated mesh goes end to end: Rodin → Blender → Unreal
- [ ] `dv login` succeeded and a first commit reaches Diversion
- [ ] `TOOLS_USED.md` exists in the project; every tool used gets logged there for the submission form

## 9. Known gaps on this machine

| Item | Status | Action |
|---|---|---|
| Free space on `/` | 52 GB — too small for Unreal | solved: engine lives on `/mnt/cold` |
| `dotnet-sdk` | user-local SDK 10.0.404 in `~/.dotnet` | works; no pacman package needed |
| `audacity` | AppImage 4.0.2 in `~/Applications` | launches, prints a harmless libpcre2 warning |
| Diversion | CLI installed, **not signed in** | `dv login` needs one browser round-trip |
| Unreal MCP | not enabled yet | needs the GUI editor once: Plugins → enable, then Auto Start Server |
| API keys (§6) | none set | claim credits first, then export the keys |
| Port 8000 | used by local MCP servers on some setups | move Unreal MCP to another port if it collides |
