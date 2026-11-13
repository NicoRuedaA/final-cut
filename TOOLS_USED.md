# Tools Used — FINAL CUT

Every external tool or service that touched this project, one line each. The jam submission form asks for this
list, and the partner prizes depend on accurate attribution. Keep it in sync as tools are added; a tool that
never produced anything should say so.

## Engine and development

| Tool | Version | What it does here |
|---|---|---|
| Unreal Engine | 5.8.4 (CL 58902052) | Game engine. Prebuilt Linux binary at `/mnt/cold/UnrealEngine/UE_5.8` |
| Unreal MCP (`ModelContextProtocol`) | bundled with 5.8 | Lets agents inspect and edit the open level over HTTP at `127.0.0.1:8000/mcp` |
| Claude Code | 2.1.323 | Primary agent for design decisions and gameplay code |
| Codex CLI | 0.168.0 | Concept art generation (`image_generation` feature) |
| opencode | 2.2.7 | Bulk text generation through the OpenDesign provider (DeepSeek V4.1) |
| Blender | 5.2.2 LTS | Mesh cleanup, rigging prep, export to Unreal |
| Diversion CLI (`dv`) | 1.6.1149 | Version control for Unreal binary assets. **Not signed in yet** |
| Git + GitHub CLI | 2.56.0 / `gh` | Source control of code and text; repo is `NicoRuedaA/final-cut` |
| .NET SDK | 10.0.404 | User-local install; UnrealBuildTool uses the engine-bundled copy |
| NVIDIA driver | 615.78.08 | RTX 4060 8 GB, Vulkan 1.4 |

## Audio

| Tool | Version | What it does here |
|---|---|---|
| Audacity | 4.0.2 (AppImage) | Narration editing and sound cleanup |

## AI asset services

Claimed or configured, listed for the submission form. Mark each one with what it actually produced before
submitting — an unused credit should not claim credit for the game.

| Service | Status | Intended use |
|---|---|---|
| Rodin | not used yet | Image-to-3D meshes |
| Tripo | not used yet | Text-to-3D and auto-rigging |
| Meshy | not used yet | Text-to-3D alternates |
| fal | not used yet | Image and video generation |
| PBRgen | not used yet | Texture generation |

## Browser automation

Used once, to complete the Epic login and fetch the engine download on a machine with no operator present.
Not part of the game and not shipped.

| Tool | What it did |
|---|---|
| Chromium + DevTools protocol | Drove the Epic OAuth flow and extracted the signed engine download URL |
| `grim` + `tesseract` | Screenshot and OCR to verify the editor window actually rendered |
