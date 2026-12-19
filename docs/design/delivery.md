# SDK profiles and host acceptance criteria

**Public beta 0.1.0.** For GTA VI 1.0.2.1 on PS5 in single-player story mode, use the separately supplied Leonida Menu v0.7.1 with Lua4u v13 and [Symbols v1](../guides/game-symbols.md). The checks below describe how to evaluate a build. They do not certify every operation on that build.

## Development targets

The portable SDK defines 20 experimental profiles. [Compare the operation lists](../../api/compatibility.md) before choosing a target.

- [Symbols v1](../guides/game-symbols.md) extends Textures v1 with game artwork for controller buttons and static blips.
- [HUD v1](../guides/hud.md) and [Story v1](../guides/story.md) cover overlays and basic gameplay actions.
- [Canvas v1](../guides/canvas.md) adds drawing primitives and local modules. [Canvas v2](../guides/canvas-v2.md) increases memory, package and drawing budgets. [Canvas v3](../guides/canvas-v3.md) adds text layout, filled circles and orthogonal paths.
- [Settings v1](../guides/settings.md) adds private settings. [Map v1](../guides/map.md) adds markers. [Motion v1](../guides/motion.md) reads local animation progress.
- [Canvas v4](../guides/canvas-v4.md) adds layout helpers and clipping. [Status v1](../guides/status.md) reads local character and vehicle state. [Controls v1](../guides/controls.md) adds temporary input focus among SDK mods. [Analog v1](../guides/analog.md) reads sticks and triggers.
- [Canvas v5](../guides/canvas-v5.md) adds diagonal paths, arcs and convex polygons.
- [Rider v1](../guides/rider.md) reads the local seat and ragdoll state.
- [Canvas v6](../guides/canvas-v6.md) rotates shapes around a local pivot.
- [Pursuit v1](../guides/pursuit.md) models a temporary star cap and an ordinary pursuit clear. This profile is available only in the simulator.
- [Clock v1](../guides/clock.md) adds a single clock advance with day rollover. The [Clock AI reference](../../llms-clock.txt) lists 110 operations and 17 permissions.
- [Notices v1](../guides/notices.md) extends Clock v1 with temporary notices and an updatable prompt. Its [AI reference](../../llms-notices.txt) lists 113 operations and 18 permissions. All three new operations need both `hud.notify` and `graphics.draw`.
- [Textures v1](../guides/textures.md) adds four PNG operations to Notices v1. The [AI reference](../../llms-textures.txt) lists 117 operations and 19 permissions. [Atlas](../../samples/atlas/main.lua) uses the entire 4,096-pixel allowance for a single RGBA icon.

Pursuit v1 and Clock v1 extend Canvas v6 independently. Use [Truce](../../examples/truce/main.lua) to simulate pursuit changes and [Hourglass](../../examples/hourglass/main.lua) for clock changes. [Beacon](../../examples/beacon/main.lua) demonstrates Notices v1, which inherits clock changes and excludes pursuit controls.

Check the target profile before choosing from the [21 examples](../../examples/README.md). [Base Menu](../../examples/base-menu/main.luau) targets Symbols v1. Passing preflight cannot establish callback behaviour or hardware support.

## Current evidence

The [developer simulator](../guides/simulator.md) registers all 221 operation names in the full SDK catalog. It models behaviour for supplied inputs. Registration does not guarantee complete semantics. Only the scenarios actually exercised provide behavioural evidence.

| Check | Evidence | Still required |
|---|---|---|
| [New project](../guides/create.md) | Two source templates, CLI creation and source ZIP comparison, simulated in both languages on each profile | Review the actual mod, test host capabilities and measure runtime costs |
| [Static inspection](../guides/inspect.md) | Source byte counts, package checks and optional size and SHA-256 of a supplied finished bundle | Build provenance, measured VM use and compatibility review |
| [Example packages](../../examples/README.md) | Simulated speed changes, a coordinate display toggle, one waypoint request and a settings reload | Correct live observations and ownership checks |
| [Runtime tests](../../tests/runtime/) | Scripted tick and draw dispatch, failure cases, quota boundaries and cleanup | Isolation, real timing and hardware resource measurements |
| [Shared input](../guides/session.md) | A mixed Lua and Luau scenario, simultaneous focus requests, recovery after HUD refusal and disconnect | Live controller timing and overlay visibility |
| [Frame preview](../guides/runtime-graphics.md) | Ordered commands, local counters and [combined HUD traces](../guides/compose.md) | Game composition, real typography and texture decoding |

Use `python3 tools/check.py` from the SDK root for checks that never run package code. Only execute sources you have personally reviewed, including local imports, runtime and tests. The simulator requires `--trusted` and a trusted interpreter. It has no sandbox.

## Design decisions

| Decision | Consequence |
|---|---|
| Keep this project independent | Public tooling can be tested without access to proprietary code, accounts or game assets. A platform adapter is maintained separately. |
| One contract for Lua 5.4 and Luau | The portable boundary uses explicit types and errors. A module graph uses exactly one language. |
| Draw independent of tick | Authors control all layout. A missed simulation update cannot justify blocking rendering. |
| Changes go through typed requests | Games can delay or refuse work. Authors must wait for actual completion. |
| Reversible state is leased | Stop, reload and loss of ownership have explicit semantics. |
| Author-time artifacts derive from a registry | Every operation can be checked against docs and tools. A proposal does not grant live availability. |
| No general native dispatch | Review ownership, type, budget and side effects before exposing a behaviour. Anonymous internal identifiers stay private. |

## Development sequence

### Gate 0 · Contract review

Run registry validation, reproducibility checks, package fixtures and example probes. Resolve ambiguous unit conventions, ownership, failure codes and callback order before freezing a revision. Follow the [SDK license](../../LICENSE.md) when sharing free mods. The Community License prohibits paid mods and separate SDK distribution.

### Gate 1 · One vertical demo

The [Road speed example](../../examples/speedometer/main.luau) already runs against a [synthetic drive](../../fixtures/speedometer.json). The fixture exercises two speeds, a revoked permission and a player on foot. Next, reproduce this path in a game host with package discovery, partial grants, SDK import, callback registration, vehicle snapshots, drawing and invalidation on stop. Exercise equivalent packages in both languages. Use the following cases as acceptance criteria.

| Snapshot | Expected behaviour |
|---|---|
| No current player | No dashboard and no crash |
| Player on foot | No vehicle lookup beyond Player.vehicle |
| Valid vehicle at 10 m/s | Dashboard label 036 km/h in the safe area |
| Stale vehicle handle | No retained speed or pending draw |
| Read or draw grant revoked | Dashboard disappears within the next completed frame |
| Stop or reload while displaying | Old list retired, no duplicate callbacks |
| Slower simulation than render | No blocking calls or input replays |

### Gate 2 · Resource and timing tests

Keep source bytes, finished file size, transport payload and VM allocation separate. [Static inspection](../guides/inspect.md#measure-a-finished-bundle) counts the supplied files. It cannot infer transport overhead, runtime allocations or peak usage from source size. For Canvas v2 and its extensions, 16 MiB is the per-script VM ceiling. The 16-script target gives no guarantee that every script can reach that ceiling simultaneously.

In a host test, collect current and peak allocations per script and total memory across scripts. Track external resources separately. Match each sample to the package and generation. Compare commands charged to each mod, commands exported after clipping, and requests that fit the shared 72-command frame. Report local refusals separately from panels skipped during composition.

For Notices v1, include notices and prompts in the same 72-command budget as custom overlays. Exercise a full queue, prompt replacement and revocation of either required permission while a request is pending. Check for stale messages after a suspension or reload.

Exercise independent tick and draw with variable cadence, slow starts, oversized sources, decoded-image budgets, invalid inputs, unbalanced clips, late completions and duplicate acknowledgements. Compare expected command sequences instead of relying exclusively on screenshots. Measure CPU, allocation, command counts and missed frames with multiple mods. Reject or reduce budgets based on evidence.

### Gate 3 · One reversible action and one one-shot

Exercise a four-second [Focus](../../examples/focus/main.luau) lease and a confirmed waypoint trip. Add the separate weather preview when weather control is supported by a host. Require a reproducible case for cancellation before commit, failure to acquire ownership, a competing writer, reload, invalid destination and loss of story eligibility. Demonstrate that undo affects only the correct state. Test manual session changes separately from regular unload.

### Gate 4 · Expand by family

Integrate vetted vehicle, entity, character and world operations into a game host in small groups. Require an owner, a test plan and a supported-profile entry per operation. Add animations, effects, route guidance, camera and AI only after their dependency and cleanup behaviour is measured. Introduce a content catalog only for verified public IDs. A module may ship partially.

### Gate 5 · Creator distribution

Publish versioned references and compatibility reports only after approval. Keep optional menu frameworks, sample themes and third-party adapters in their own packages. Build a minimal Lua menu library only after the primitives can independently express several distinct interfaces. A community author must remain free to choose a different navigation model.

## Reproducible simulation

Keep source fixtures synthetic. Do not include real credentials, captures, game files or proprietary recordings. Record the SDK revision, interpreter, grants and fixture. Compare the output events, frame commands and final store on repeated runs. A script fault can produce a trace and exit code 3. Inspect the event stream even when the final state is stopped.

The [fixture and trace guide](../guides/simulator.md) documents the supported fields. The optional [example probes](../../tests/probe.py) still use small test doubles for targeted checks. They execute code and require the same review. Results from either approach must be labelled as simulated.
