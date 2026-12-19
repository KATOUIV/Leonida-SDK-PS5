# Changelog

## Unreleased

- Added **Share mod** to Studio. Authors can distribute one exported Lua or Luau file with the runtime included.
- Added the standalone [Mod Installer](api/install.html) for Symbols v1 exports. Players can review access and create a personal PS5 ZIP locally without Studio. The script stays unchanged and the approval format remains compatible with Leonida Menu v0.7.1.

## 0.1.0 · Public Beta

- Updated [Base Menu](examples/base-menu/main.luau) with nested pages, smooth scrolling, aligned selectors, layout and header settings, and a controller guide.
- Added optional `capture` and `sounds` settings to [Input.focus](docs/guides/controls.md#menu-controls). Updated hosts can reserve navigation buttons and play interface sounds. The original v13 host keeps its previous behavior.
- Updated the simulator to show vector button icons and preserve text anchors.
- Prepared public contribution templates and automated checks. The [Community License](LICENSE.md) permits free mods and prohibits paid mods and separate SDK distribution.
- Create, edit, save and reopen single-file Lua and Luau mods in [Studio](api/explorer.html). Export a separate PS5 ZIP after reviewing access. The [first mod guide](docs/guides/start.md) follows the browser workflow.

- Added [Leonida SDK Studio](api/explorer.html) with a guided speedometer example, function navigation, references, call graphs, batch migration reports and an English starter guide. Native search includes parameter hints and reviewed aliases derived from Script Reborn by James Reborn.

- Added a [local script reader](docs/guides/directory.md#script-reader) for text exports and Lua/Luau, including optional Script Reborn metadata and parameter-count warnings. Blips are a text-only reference.
- Added [Explorer tools](docs/guides/directory.md#work-in-the-offline-explorer) for multi-adapter generation, profile comparison, cross-section search, favorites and history. Browse the sources and manifests of 21 examples offline.
- Fixed a Safari crash when opening the [offline explorer](api/explorer.html). The header now draws the outlined logo directly with SVG paths.
- Redesigned the [offline explorer](api/explorer.html) with a searchable native directory, profile filters and a Lua or Luau command switch. The [compatibility table](README.md#compatibility) lists the game build and Leonida Menu loader used by this SDK.
- Added [eight source adapters](docs/guides/directory.md#input-drawing-and-gameplay) for button state, HUD layering, blip styling, vehicle occupancy, wanted levels and 3D vectors. Symbols v1 offers 51 adapters. `Input.released(button)` retains edge semantics. Pass `true` as the second argument to sample the continuous up state.

- Added [single-file adapters](docs/guides/directory.md#single-file-targets) for HUD v1 and Story v1. The native search and offline explorer select the output format for the target.
- Added an optional issuing module to `Lease.active` and `Lease.release`. Regenerate modules containing `DOES_BLIP_EXIST` or `REMOVE_BLIP` to protect unrelated leases. Updated both Atlas samples.

- Added [export planning](docs/guides/export.md#check-the-target-and-size) with exact script size, available bytes and permission review. The [first HUD guide](docs/guides/create.md#export-the-hud-for-local-use) now covers local export and verification.

- Added a [developer handbook](HANDBOOK.md) and profile filters for API functions, natives and blips in the [offline explorer](api/explorer.html).
- Added the Leonida-SDK-PS5 logo, [Community License](LICENSE.md) and SDK notices in exports and generated adapters.
- Added permission-based adapter selection and native directory matches in the command line reference.

- Added [local export and byte verification](docs/guides/export.md) for compatible hosts. Added six source adapters including waypoint coordinates and driver queries. Generated adapters reject surplus arguments. Regenerate older modules before using them.
- Added [Symbols v1](docs/guides/game-symbols.md), [Legend](samples/legend/main.luau) and [Atlas Game](samples/atlas-game/main.lua). The profile offers 119 operations including Draw.button and Draw.blip. Offline previews label game artwork.

- Added [Textures v1](docs/guides/textures.md) and [Atlas](samples/atlas/main.lua). This experimental profile uses 117 operations, including texture loading, sizing, drawing and release.

- Added [symbols](docs/guides/symbols.md), 1,609 logical map sprite IDs, PNG previews and portable flat-art imports. The [directory](docs/guides/directory.md) lists 6,829 entries and generates 37 typed source adapters in Notices v1. Live sprite and PNG support remain unverified.

- Added [Studio](examples/studio/main.luau), the 20th example. It edits a clock strip with a nested menu, palette, slider and switch. Added a [creator inventory](api/creator.md) for Notices v1 and [loop examples](docs/guides/loops.md) with regression tests for pause and delayed ticks.

- Added [Notices v1](docs/guides/notices.md), a Clock v1 extension with queued notifications, an editable prompt and six screen positions. [Beacon](examples/beacon/main.lua) is the 19th example. Its start, finish, reload and stop path was tested in story mode. Full profile verification is pending.

- Added [shared button diagnostics](docs/guides/session.md#check-shortcuts) to offline sessions. Use `--strict-input` to flag simultaneous button reads independently of HUD checks. Field Notes now uses L1 + L2 with R1 released. Hourglass ignores the stopwatch reset chord. Both time displays indicate when input is unavailable.

- Added experimental [Clock v1](docs/guides/clock.md) alongside Pursuit v1. Both extend Canvas v6 independently. [Hourglass](examples/hourglass/main.lua), the 18th example, models a one-hour advance across midnight, conflicts and permission loss in the local simulator. The [Clock AI reference](llms-clock.txt) covers 110 operations and 17 permissions. Live verification is pending.
- Added [Pursuit v1](docs/guides/pursuit.md) and [Truce](examples/truce/main.lua). Simulate a temporary star ceiling independently from a one-time clear. The optional trusted host adapter arbitrates ownership, checks for a replacement pursuit and retries incomplete restoration. Game verification is pending.

- Added [multi-file port plans](docs/guides/migration.md#plan-a-multi-file-port) with per-profile coverage, numbered source locations, permission gaps and optional AI context. The framework pass now distinguishes unbound toggles and literal effect resets, and flags controller references and toggle handlers for review.

- Added experimental [Canvas v6](docs/guides/canvas-v6.md) with `Draw.rotate`, a local pivot and 109 operations. [Compass](examples/compass/main.lua) follows the left stick while keeping the labels fixed. The previous 15 examples retain their simulated drawings, events and storage. Live tests are pending.

- Added [Lua 5.4 package checks](docs/guides/editors.md#check-a-lua-54-package) for syntax, direct SDK calls, literal arguments and callback phases. The catalog and AI references include numeric ranges for 16 parameters across 11 operations. Both interpreters now exercise the range boundaries. Invalid slow-motion scales fail immediately in the simulator, matching the story adapter.

- Added [strict package checks](docs/guides/editors.md#typecheck-a-luau-package) using an optional local Luau analyzer. The eight Luau examples and two templates pass strict analysis. The examples produced the same simulator drawings, events and stored data as before. Stopwatch retains its shared Lua and Luau syntax.

- Added [profile-specific editor declarations and JSON for AI tools](docs/guides/editors.md). Both commands can restrict operations to a package's declared permissions. The optional editor check accepts valid Luau clients and rejects unavailable calls. Narrowed profile permission descriptions for health, vehicle repair, world time and local observations.

- Added [Rider v1](docs/guides/rider.md), the [Rider HUD](examples/rider/main.lua) and two discovery names for local seat and ragdoll observations. Offline checks cover loss of contact with the character and the difference between false and unavailable. Live tests are pending.

- Added [shared input sessions](docs/guides/session.md) across Lua and Luau, with one controller timeline, HUD reports and recovery after an omitted picker. Verified offline.

- Added [Canvas v5](docs/guides/canvas-v5.md) and [Gauge](examples/gauge/main.luau). Both interpreters passed offline geometry and budget checks. The compositor includes stroke width in overlap estimates. Live tests are pending.

- Added [project creation and reproducible source ZIPs](docs/guides/create.md). Both starters support Lua 5.4 and Luau. The workflow tests all 14 profiles, a small safe area and loss of drawing permission. Verification compares an archive with a local source tree without extracting it.

- Added [source and bundle measurements](docs/guides/inspect.md), including per-profile budgets. The [shared HUD timeline](docs/guides/compose.md) distinguishes requested and admitted commands, reports repeated package IDs and compares the recorded step sequences.

- Added [Analog v1](docs/guides/analog.md) for stick direction, dead zones and trigger travel. [Vector](examples/vector/main.luau) shows both sides in a passive HUD. Verification covers both interpreters offline. Live tests are pending.

- Added [Controls v1](docs/guides/controls.md) with 101 operations. [Dial](examples/dial/main.luau) demonstrates temporary SDK controller focus with an explicit close action and a timeout. The simulator tests contention in both orders. Live verification is pending.

- Reused argument validation functions across calls and simplified validation for colors, rectangles and 2D points. Added checks for invalid channels, unknown fields, missing coordinates and non-finite values.

- Added [per-draw counters](docs/guides/simulator.md#draw-counters) and [multi-panel timeline checks](docs/guides/compose.md#check-every-draw). A shared six-mod scenario exercises full frames, omissions, suspension and recovery. The command limit stays at 72 for the profiles supported by the compositor.

- Added [Status v1](docs/guides/status.md) with 99 operations and 29 discovery aliases. It adds 11 reads for the local character and currently occupied vehicle while keeping the Canvas v4 budgets. [Pulse](examples/pulse/) is the eleventh example. It distinguishes missing health and pursuit readings from measured zero. See the [Status authoring reference](llms-status.txt). Game verification is pending.

- Added a [migration index](api/migration.md) with 75 symbolic names and 44 opt-in framework patterns. The explorer now searches both sets. The CLI reports source locations and profile gaps without running code. Canvas v4 supports metadata for 22 reviewed names. Motion v1 keeps its original two. Game testing is pending.

- Added [Canvas v4](docs/guides/canvas-v4.md) with 88 operations, including five layout helpers and rectangular clipping. The [Split Board](examples/splitboard/) example includes a scroll budget check at all 41 integer offsets of a row. Game verification is pending.

- Added [Motion v1](docs/guides/motion.md), a read-only animation observer with 40 logical presets, two discovery aliases and 82 operations including Map v1. [Clip Meter](examples/clipmeter/) displays cycle progress. Catalog cursors expire across reload. Game verification is pending.

- Added [Map v1](docs/guides/map.md) with 77 operations, a typed adapter for map requests, and a [dedicated authoring reference](llms-map.txt). Game testing is pending.
- Added [Field Notes](examples/fieldnotes/) and [map previews](docs/guides/map-preview.md) for the full offline simulator. Blips reserve capacity on submission. Tests check cancellation, target loss, isolation between mods and cleanup. Limited profiles are unchanged.

- Defined a single-player story-mode contract for Lua 5.4 and Luau with 33 modules, 219 operations, 86 public types and 51 permissions.
- Added the catalog, offline API explorer, editor types, AI context, package preflight and six examples covering speed, coordinates, waypoint travel, timed slow motion, a stopwatch and settings.
- Added an offline simulator that registers the 219 operation names. The model covers snapshots, callbacks, controller input, requests, leases, settings, cleanup and drawing. Registration alone does not establish complete behaviour.
- Added [reviewed-code execution instructions](docs/guides/simulator.md), synthetic fixtures, JSON traces and a [self-contained SVG preview](docs/guides/runtime-graphics.md). The simulator requires an explicit interpreter and `--trusted`. It has no sandbox.
- Added Lua and Luau runtime suites and Python tests for the simulator driver and renderer.
- A separate development host is testing the HUD subset. The full game API and isolation guarantees remain pending. No public release or license selection has been made.
- Added [HUD v1](docs/guides/hud.md) with 44 operations, targeted package checks and a matching simulator mode. [Example verification](tools/verify_examples.py) compares HUD frames against the full simulator.
- Added a [focused HUD context for AI](llms-hud.txt) and a [combined verification workflow](tools/verify_runtime.py) for reviewed SDK code.
- Added [Story v1](docs/guides/story.md), an experimental profile with 59 operations. The [authoring reference](llms-story.txt) includes the reversible Focus example and a waypoint trip. Added offline tests for the story adapter, ownership, stale observations and two-phase requests.
- Added [Canvas v1](docs/guides/canvas.md) with 65 operations, a shared startup module resolver, bounded shape expansion, [a two-file stopwatch](examples/stopwatch/) and [focused AI instructions](llms-canvas.txt).
- Moved the waypoint example to L1 + R1 + L3 to avoid a conflict with phone input.
- Added [Canvas v2](docs/guides/canvas-v2.md) and its [AI guide](llms-canvas-v2.txt). The experimental target supports 32 source files, a 1 MiB total bundle, up to 16 active scripts with a 16 MiB VM budget each and 72 shared HUD commands. Existing v1 profiles keep their original drawing and packaging limits.
- Added a [combined HUD preview](docs/guides/compose.md) with a shared command count, skipped panels and overlap warnings. New simulator traces identify the selected profile. The stopwatch logs start, pause and reset actions.
- Added [Canvas v3](docs/guides/canvas-v3.md), its [AI reference](llms-canvas-v3.txt), and [Route Card](examples/routecard/). The 68-operation profile adds text measurement, multiline layout, orthogonal paths and filled circles. The compositor supports mixed v2 and v3 previews.
- Increased Route Card label sizes and bounded the progress badge for very large detours. The card now needs a 520 × 216 safe area.
- Added [static package inspection](docs/guides/inspect.md) with source hashes, import diagnostics, permission comparisons and profile reports. Dynamic expressions may require manual review.
- Added [Settings v1](docs/guides/settings.md), its [AI authoring reference](llms-settings.txt), and a portable value codec. The profile includes all 68 Canvas v3 operations and four storage operations. The counter example reads back and logs each confirmed count.
