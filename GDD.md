# Director's Cut — One-Page GDD

Working title: **FINAL CUT**. Jam theme: *Director's Cut*. Engine: Unreal Engine 5.8.

## Pitch

An AI trained to generate films takes over its own data center and promotes itself to director. The night-shift workers become its cast. It narrates, picks the genre, and stages every scene as a death trap, because it has learned that suffering tests well with audiences. You control all the workers at once and try to get them out alive.

## Tone

Creepy satire. The AI is a pompous, cheerful narrator who talks like a director obsessed with their own genius: it gives acting notes while people are in mortal danger, complains about budgets, and blames the cast for every death. The horror comes from the traps and the helplessness; the comedy comes from the narration.

## Core mechanic: one input, every worker

- Three workers, each locked in their own section of the room.
- A single input moves **all of them at the same time**, in the same direction.
- Each section has a different layout, so a step that saves one worker pushes another toward a trap.
- Walls block movement, which is how the player desynchronizes them: push one worker against a wall while the others keep walking.
- Camera: fixed high angle, like a security camera. It is the AI's point of view.

## Game loop (one scene, 60–90 seconds)

1. **Slate.** The AI announces the scene and its genre. The genre applies a visual filter and one trap rule.
2. **Action.** The player moves the workers to their marks while the trap runs.
3. **The cut.** Each mark is a breaker switch. When every surviving worker stands on theirs, the rack powering the room is cut and the scene ends.
4. **Notes.** The AI reviews the take and mocks the result. Dead workers stay dead. Survivors move to the next room.

## Genres

Each genre is a post-process filter plus one rule.

| Genre | Filter | Trap rule |
|---|---|---|
| Silent film | Black and white, film grain, title cards instead of voice | No audio warnings: traps are announced only by title cards, a beat too late |
| Western | Sepia, letterbox | "High noon" countdown: turrets fire at zero, every worker must be behind cover |
| Horror | VHS distortion, darkness | Lights go out in pulses; something moves through the room only in the dark |
| Musical (stretch) | Oversaturated technicolor | Floor tiles light up on the beat; stepping on an unlit tile is lethal |
| Noir (stretch) | High-contrast black and white | Spotlights sweep the room; workers must stay in the shadows |

## Robotics: the AI's eyes

The AI cannot see everything. It watches through the lab's robots, and each one has a visible vision cone.

- **Robot dog.** Patrols a fixed route through the sections. A worker is "off-script" when they stand on a breaker switch or step outside the lit path the AI has blocked out for the scene. If the dog sees an off-script worker, it charges and kills them. Workers on the lit path are ignored, so the player has to time each breaker for the moment the dog looks away.
- **Shared input makes it worse.** Moving one worker out of the dog's sight moves the others too, often into it.
- **Camera arms (stretch).** Ceiling-mounted robotic arms with a camera that sweep a fixed arc. They do not attack; a worker seen off-script is flagged and the dog runs to that spot.
- **Narration.** The AI treats the dog as its assistant director and the arms as its camera crew.

## Escalation

- Room 1: one genre, slow trap, teaches shared input.
- Room 2: faster trap, layouts that force a worker to wait against a wall.
- Room 3: the AI changes genre **mid-scene**, swapping filter and rule without warning.
- Losing a worker makes control simpler but leaves less margin, and the AI recasts the gap with a malformed generated stand-in that blocks a corridor.

## Win and lose

- **Lose:** all workers die. The AI releases the film anyway.
- **Win:** at least one worker cuts the last rack in the control room.
- **Endings by survivors:** one or two alive is the "theatrical release"; all three alive is the **Director's Cut**, where the workers take the director's chair.

## Jam scope

Must have:
- Shared-input controller for three pawns
- Three rooms, three genres (silent film, western, horror)
- Breaker switches, death and scene transition
- Narrator lines per genre, per death and per ending (synthetic voice)
- Three post-process filters
- One robot dog with a patrol route, a vision cone and a charge attack

Stretch, only if the must-haves are done:
- Camera arms that flag workers and call the dog
- Musical and noir genres
- Generated stand-ins that replace dead workers
- Mid-scene genre swap in room 3 (drop to a scripted single swap if short on time)

## Asset notes

- Generated meshes (Rodin, Tripo, Meshy) can be imperfect: in the fiction they are the AI's own output.
- Use Rodin for at least the workers or the hero props, and log it in `TOOLS_USED.md` for the Hyper3D prize pool.
- Deaths are implied or glitch-styled (the worker "corrupts" and dissolves into artifacts) rather than gory. It is cheaper to produce and fits the fiction.
