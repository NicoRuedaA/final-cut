# Agent Instructions — FINAL CUT (Epic MegaJam)

Jam game built in Unreal Engine 5.8. Design lives in `GDD.md`, workstation setup in `SETUP.md`.

## Work log (mandatory)

Everything done on this project must be recorded in `DEVLOG.md`, because the log is the source for the jam diary.

- Append an entry after every piece of work: design decisions, code, generated assets, imports, builds, playtests, failures and things that were tried and discarded.
- Write the entry before reporting the work as finished. Work without a log entry is not done.
- Newest entry at the bottom. Never rewrite or delete earlier entries; correct them with a new entry.
- Each entry uses this shape:

```markdown
## YYYY-MM-DD HH:MM — Short title
- **Who:** agent or person
- **What:** what was done, in one or two sentences
- **Why:** the reason or the decision behind it
- **Tools:** tools and services used (Rodin, Tripo, Meshy, fal, PBRgen, ...)
- **Result:** outcome, including what failed or is still pending
- **Files:** paths created or changed
```

## Concept art (Codex)

Codex CLI generates the concept images. They are reference only: they decide what to build next and never ship in the game.

- Generate a concept before producing a 3D asset, a room layout or a genre filter, so the direction is approved on a cheap image first.
- Save images in `concepts/`, named `<subject>_<variant>.png` (for example `robot-dog_01.png`), with the prompt next to each one in `concepts/PROMPTS.md`.
- Generate two or three variants per subject and let the project owner pick. The picked image becomes the reference for the asset pipeline (Rodin, Tripo, Meshy) and for the filters.
- Keep the prompts consistent with `GDD.md`: AI data center, fixed high security-camera angle, creepy satire, one film genre per scene.
- Log every generation session in `DEVLOG.md` and list Codex in `TOOLS_USED.md`.

## Bulk text (opencode + DeepSeek)

opencode is the tool for running DeepSeek. Use it for cheap, high-volume text: narrator line variants, title cards, item and room descriptions, boilerplate.

- Design decisions and gameplay code stay with Claude Code; DeepSeek output is raw material that gets reviewed before it enters the project.
- Log every session in `DEVLOG.md` and list opencode and DeepSeek in `TOOLS_USED.md`.

## Tools used

Every external tool or service that touches the project also goes in `TOOLS_USED.md`, one line each. The submission form asks for this list and partner prizes depend on it.
