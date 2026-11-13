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

- [ ] **[REQ] Unreal Engine 5.8**, one of:

      **Option A — prebuilt binary (recommended, ~1-2 h).**
      Download `Linux_Unreal_Engine_5.8.x.zip` (~25 GB) from https://www.unrealengine.com/en-US/linux while
      logged in. Then install it with the AUR package, which handles dependencies, desktop entry and MIME types:

      ```bash
      yay -S unreal-engine-bin      # expects the zip in the build directory; it prints the path
      ```

      The package is flagged out-of-date upstream (5.8.2) but still installs 5.8.x correctly. If you prefer
      no AUR package, unzip anywhere and run `Engine/Binaries/Linux/UnrealEditor` directly — you then own
      every missing library yourself.

      **Option B — compile from source (~5-6 h on this CPU).**

      ```bash
      yay -S unreal-engine-src-5.8   # 5.8.4, pulls the toolchain and builds
      ```

      A source build is what you need for consoles and for NvRTX; for a jam it is usually not worth the hours.

- [ ] **[REQ] C++ toolchain.** Unreal bundles its own clang for Linux (5.8 targets clang 20.1.8 in
      `Engine/Config/Linux/Linux_SDK.json`) and `Setup.sh` downloads it. Your system clang 23 is **not** used
      to build the engine, so leave it alone. What you do need:

      ```bash
      sudo pacman -S --needed base-devel cmake ninja dotnet-sdk
      ```

      `dotnet-sdk` is currently **missing** (only `dotnet-runtime` is installed). UnrealBuildTool will not run
      without it. `base-devel`, `cmake`, `ninja`, `clang`, `lld` and `llvm` are already present.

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

## 7. Launching the editor on Wayland

Unreal 5.8 runs on Wayland but prefers X11 for some editor panels. If you get a blank window, a crash on start
or broken input:

```bash
# Force the X11 backend through XWayland
SDL_VIDEODRIVER=x11 /opt/unreal-engine/Engine/Binaries/Linux/UnrealEditor

# Or, in a source build
SDL_VIDEODRIVER=x11 /path/to/UnrealEngine/Engine/Binaries/Linux/UnrealEditor
```

Keep the discrete GPU selected (`prime-run` is not installed; this box is NVIDIA-primary, not PRIME offload).
First launch is slow — shader compilation and DDC population can take 10+ minutes and looks like a hang.

## 8. Final check

- [ ] `dotnet-sdk` and `audacity` are installed (`dotnet --list-sdks` shows an SDK, not only a runtime)
- [ ] Unreal opens a blank C++ project and compiles it
- [ ] Claude Code lists the Unreal MCP server as connected and can read the open level
      (`/mcp` inside Claude Code should show `unreal-mcp` connected)
- [ ] One generated mesh goes end to end: Rodin → Blender → Unreal
- [ ] `dv version` works and `dv login` succeeded; a first commit reaches Diversion
- [ ] `TOOLS_USED.md` exists in the project; every tool used gets logged there for the submission form

## 9. Known gaps on this machine

| Item | Status | Action |
|---|---|---|
| Free space on `/` | 52 GB — too small for Unreal | install the engine onto `/mnt/active` or `/mnt/cold` |
| `dotnet-sdk` | missing | `sudo pacman -S dotnet-sdk` |
| `audacity` | missing | `sudo pacman -S audacity` |
| Diversion | not installed | CLI via `get.diversion.dev`, then `dv login` |
| API keys (§6) | none set | claim credits first, then export the keys |
| Port 8000 | used by local MCP servers on some setups | move Unreal MCP to another port if it collides |
