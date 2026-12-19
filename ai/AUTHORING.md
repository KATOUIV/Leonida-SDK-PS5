# Authoring a community mod with AI

Target **Leonida SDK public beta 0.1.0**. For GTA VI 1.0.2.1 in PS5 story mode, use the separately supplied Leonida Menu v0.7.1 with Lua4u v13 and the experimental [Symbols v1 profile](../llms-symbols.txt). Confirm the user's target before suggesting a different profile.

For a first mod, open [Studio](../api/explorer.html) locally and follow the [browser walkthrough](../docs/guides/start.md). A single-file project can be edited and exported without Python. [Base Menu](../examples/base-menu/main.luau) is a starting point for interactive Luau menus. Its shortcut is L1 + R3 with R1 released.

The [SDK license](../LICENSE.md) allows free mods. Preserve SDK notices and exclude local `.grant` files from shared mods. The Community License prohibits paid mods and separate SDK distribution.

Use `sdk.py native NAME --profile PROFILE` and read `directory.entries[].placement` and `generate` for adapters. For HUD v1 and Story v1, paste [one inline block](../docs/guides/directory.md#single-file-targets) after directives. Other profiles accept a local module. Capture each SDK result before passing it on. Use `L.Lease.release(marker, "Blip")` for map-only cleanup. Regenerate old marker modules before export.

For a single menu action use `Input.released(button)` or the generated `IS_CONTROL_JUST_RELEASED`. Only use `Input.released(button, true)` or `IS_CONTROL_RELEASED` for the continuous up state. Check the second result on void operations such as `Draw.layer`. [Adapter examples](../docs/guides/directory.md#input-drawing-and-gameplay) include permissions for obtaining references.

For mapping a name, run `python3 tools/directory.py natives NAME --profile PROFILE --json`. Use only the adapter signature for this target. See [the directory](../docs/guides/directory.md). For controller glyphs use [symbols](../docs/guides/symbols.md) on Canvas v5 or later descendants. Look up `BlipStyle.sprite` with `tools/directory.py blips`. Use [Textures v1](../llms-textures.txt) and `assets/` for PNGs. For older Canvas v2 descendants a PNG module can draw portable flat art within the command budget.

For game artwork select [Symbols v1](../docs/guides/game-symbols.md). Use Draw.button for prompts and Draw.blip for static HUD icons. Blip.place and Blip.restyle control map markers. Never substitute a hand-drawn shape without asking.

The offline simulator registers 221 operations across 33 modules. Symbols v1 declares 119 operations. Check the [profile comparison](../api/compatibility.md), exercise explicit test inputs and describe what you observed. Neither static checks nor simulation can establish console compatibility.

Read the [creator inventory](../api/creator.json) when targeting Notices v1. Only use declared IDs and operations. Keep simulator-only features separate. See [loops](../docs/guides/loops.md) for bounded work and [the Studio panel example](../examples/studio/main.luau) for editing a preview before applying it.

Keep the selected profile explicit across inspection, simulation, export and verification. For a read-only [size and permission plan](../docs/guides/export.md#check-the-target-and-size) use `python3 tools/export_plugin.py samples/legend --profile symbols-v1 --name Legend --plan`. Substitute the actual package, profile and file stem. Check `fits` and review warnings before export. A plan provides no consent and cannot measure running VM memory.

For an installable local plugin follow [Export](../docs/guides/export.md). Review every source, module and asset with the user. Request only permissions that they have approved. Keep the local receipt out of shared source archives. Select Symbols v1 for the newest supported export. Pursuit v1 is simulation only.

For a new package use [the creation workflow](../docs/guides/create.md). Choose a unique ID, supply the public author credit and select one entry language. Start with `sdk.py init` in a new folder. The blank template has no permissions. The optional HUD requests only `graphics.draw`. Respect existing files and use `inspect` on an existing project. Keep the chosen profile consistent. For a requested source archive use `pack --out` outside the package and compare it with `pack --verify`. State explicitly that a source archive still needs review. Never publish or distribute it automatically.

For a limited target, select one reference first. Use [HUD](../llms-hud.txt) for read-only overlays, [Story](../llms-story.txt) for gameplay or [Canvas v1](../llms-canvas.txt) or [Canvas v2](../llms-canvas-v2.txt) for drawing with local modules. Choose [Canvas v3](../llms-canvas-v3.txt) for measured text, multiline labels, circles or orthogonal paths. Use [Settings v1](../llms-settings.txt) to persist preferences. Verify both the storage permissions and the package ID. Consume every write task and avoid writing each frame. Pass the same profile to the inspector, preflight and simulator. A Canvas gradient uses eight commands. Allow for a shared frame budget of 48 on Canvas v1 or 72 on Canvas v2 and its extensions. Count one command per nonempty line and per segment on Canvas v3 and its extensions. Keep controls distinct from the host controls and test interruption while a task is pending.

For custom scroll regions use [Canvas v4](../llms-canvas-v4.txt). Reserve space with `Layout`, push, clip, translate, draw visible rows and pop. Estimate the maximum cost between settled positions, including any partially visible backgrounds. Allow margins for whole text lines. See [Split Board](../examples/splitboard/main.lua).

For map markers, select [Map v1](../llms-map.txt) and use the [Field Notes guide](../docs/guides/map-preview.md). Retain leases, handle `LIMIT` on submission, and check cleanup against the player's original waypoint.

To read a full-body animation, select [Motion v1](../llms-motion.txt). Use only its 40 public IDs, look up labels in start or tick, and clear the display if the sample disappears. The two symbolic names are discovery hints. This target does not play animations.

For health and wanted stars, select [Status v1](../llms-status.txt) and review [Pulse](../examples/pulse/main.luau). Use `player.read` for `Player.vitals` and `Player.pursuit`. Handle missing samples separately from measured zero. Omit armour and search activity. Only the local character and the currently occupied vehicle are available. A missing `Vehicle.driver` result leaves the driver unknown. Request `ped.read` or `entity.read` only if a chosen operation needs it. Check the [profile limits](../docs/guides/status.md) and run `python3 tools/sdk.py show Player.vitals --profile status-v1` for the narrowed record.

To simulate temporary star caps and ordinary pursuit clears, use [Pursuit v1](../llms-pursuit.txt) and [Truce](../examples/truce/main.lua). Use a separate input for a clear. Keep the cap lease and release it on disable. Provide explicit ordinary-play evidence in synthetic fixtures. This profile cannot be exported.

Use [Notices v1](../llms-notices.txt) for [messages and prompts](../docs/guides/notices.md). Check both `graphics.draw` and `hud.notify`. Keep the prompt lease, submit once per action and check the task result. Budget 14 commands for two one-line cards. Choose a free `noticeAnchor` and check for shared input with `--strict-input`. See [Beacon](../examples/beacon/main.lua).

For a one-time clock change, use the experimental [Clock v1 reference](../llms-clock.txt), [guide](../docs/guides/clock.md) and [Hourglass](../examples/hourglass/main.lua). Clock v1 and Pursuit v1 extend Canvas v6 independently. Clock v1 has no pursuit controls. Request `world.read` for the display and `world.time` for `World.advance`. From a tick callback, submit 1–86,400 whole seconds once per explicit action. Check the submission error and the completed task result. A frozen clock, synchronization or another clock change can cause `CONFLICT`. Never retry automatically. Test midnight rollover and refusal in the local simulator.

For rotating shapes, use [Canvas v6](../llms-canvas-v6.txt) and [Compass](../examples/compass/main.lua). Use clockwise degrees and a local pivot. Set the clip before rotation. Restore the drawing state after every successful push, including error paths. Keep text upright. Check the [command costs](../docs/guides/canvas-v6.md) before combining panels.

For player seats and ragdoll readings, use [Rider v1](../llms-rider.txt) and [Rider](../examples/rider/main.lua). Use zero for the driver. A missing seat is unconfirmed. Clear stale state and distinguish an observed false from a missing sample.

For diagonal paths, arcs and convex shapes use [Canvas v5](../llms-canvas-v5.txt) and [Gauge](../examples/gauge/main.luau). Reserve space for every batch. A full ring uses four commands. Use the same profile when checking the package and recording traces.

Before assigning a shortcut, run [the shared controller scenario](../docs/guides/session.md#check-shortcuts) on reviewed packages with `--strict-input`. Test opening chords, extra held modifiers, repeats, release, disconnect and reload. Focus starts on the next sample. Inspect `inputConflicts` and the corresponding `inputSamples[i].readers`. Confirm effects with completions and observed state. Report the combinations actually exercised.

Test a picker beside other HUDs with the [shared input session](../docs/guides/session.md). A skipped display list can cancel a pending focus request or revoke the lease. Check the lease before applying choices and include an explicit exit. Only run reviewed deterministic packages because the simulator can execute them repeatedly.

For stick direction or trigger travel, use [Analog v1](../llms-analog.txt) and [Vector](../examples/vector/main.luau). Read both axes during ticks with `input.read`. Positive Y points down. Check availability, discard stale readings and test the dead zone, disconnect and return. A passive display needs no focus.

For a temporary interactive panel, choose [Controls v1](../llms-controls.txt) and review [Dial](../examples/dial/main.luau). Request both `input.read` and `input.focus`. Wait for a successful task result, check the lease each tick and release it on confirm, cancel, timeout, hidden UI or stop. Focus only routes input among SDK mods. Game and system controls stay active.

## Porting existing scripts

Use the [migration guide](../docs/guides/migration.md) and [machine-readable index](../api/migration.json). Run `python3 tools/sdk.py port old.lua panel.lua --profile canvas-v6 --context` with the actual files and target. Pass `--package` with an existing target folder to filter whole workflows by declared permissions. Use only the selected context for implementation. A null context means no complete workflow was selected. Check the numbered source locations, `frameworkReview` and `reviewGuidance` separately. Preserve local cleanup for resets. A profile count alone cannot establish compatibility. For a single source use `python3 tools/sdk.py migrate old.lua --profile status-v1`. Status v1 exposes 29 symbolic names for metadata lookup. Add `--framework gta6` for the supported Luau framework spellings. Inspect every unknown line, namespace mismatch, named receiver and argument manually. A suggested operation describes a workflow, with no promise of equal semantics. Require an available profile for every step and request only the permissions needed for the finished implementation. Never turn symbolic strings into callable operations. Check every task result, retain leases and plan how to release them.

## Before writing

For Lua 5.4, use [direct SDK call checks](../docs/guides/editors.md#check-a-lua-54-package) after inspection with a trusted `luac` 5.4 binary. Check the `ranges` field in `sdk.py show` or `sdk.py context` before choosing numeric constants. Bounds are inclusive. Read the operation description for additional state-dependent rules. Never assume that computed values or unobserved callback paths were checked.

For a Luau project, use [strict package checks](../docs/guides/editors.md#typecheck-a-luau-package) after static inspection when a trusted local analyzer is available. Report file, line and the actual type mismatch. Narrow optional values before calling the next operation. Avoid masking errors with casts, disabling directives or blanket assertions. Keep shared Lua and Luau sources portable.

Start with `python3 tools/sdk.py context --profile rider-v1 --package examples/dial --operation Input.focus` for a small, target-specific example. Replace the profile, package and operation with your actual target. Repeat `--operation` to include multiple calls. Look up constructors, prerequisite reads and rendering operations explicitly. The automatic helpers cover lifecycle and cleanup. Omit `--operation` for the whole permitted surface. Omit `--package` while planning a new mod or repairing a failing preflight. Compare proposed permission changes with the author before expanding a mod's scope.

The [editor guide](../docs/guides/editors.md) explains how to generate matching declarations. Use the same profile for `show`, `find`, `check`, `inspect` and simulation. The full simulator API includes operations absent from development profiles.

For several HUD mods, record the same scenario after source review. Use [the timeline check](../docs/guides/compose.md#check-every-draw) with `all` for every panel and `--strict`. Inspect the JSON even when the SVG looks complete. Fix local display list refusals in the affected operation. For shared skips, reduce the requested draw counts at the affected times and recheck all panels.

1. Translate the goal into player-visible behaviour, a trigger, an exit condition and a fallback. Choose either Lua 5.4 or Luau. If unspecified use Lua 5.4 for small scripts. The other language cannot be imported by the same package.
2. Open `api/catalog.json` or run `python3 tools/sdk.py find speed` and `python3 tools/sdk.py show Vehicle.speed`. Look up **every** operation, including setup and cleanup. Copy exact case, parameter order, type fields, units and enum strings. Inspect every entry in the `permissions` array. Use `profile.implicitErrors` as well as operation-specific errors.
3. If an operation is missing, describe the gap and adjust the feature or propose a spec addition. Never invent functions, asset IDs, input names, support claims or workarounds. Use `Catalog.find` to confirm named content and `SDK.supports` to test optional operations. Check grants with `SDK.has` and still handle denial at use time.
4. Read `docs/design/packages.md`, the relevant domain guide and one example. Create a new directory outside the SDK source tree for actual work. Do not edit the registry to make a user's package pass.

## Implementation rules

- A package has `manifest.json`, one `main.lua` or `main.luau` and optional local source/assets directories. Use `local L = require("@leonida/sdk")`. Use dot calls and one-based arrays. Declare only the permissions the mod uses.
- Register handlers during startup. No infinite loops, blocking waits or work on every frame that can be performed once. A tick reads a snapshot. A draw callback builds visuals only. Never commit game or storage changes in draw. Do not assume tick frequency.
- Handle `nil, err` before interpreting `false`, `0` or ordinary absence. Keep a pending task between ticks. Consume one terminal result exactly once. Cancel outstanding work and release owned leases on stop. Avoid keeping borrowed references across player changes.
- Use custom drawing primitives and safe-area coordinates. Reserve focus only for deliberate interaction. Release it promptly. Explain any input shared with gameplay. Do not assume a ready-made menu.
- No shell calls, network, unrelated file access, native lookup by private identifier or arbitrary execution. Keep personal data out of examples, diagnostics and public submissions.

## Check the package

Use [the static inspector](../docs/guides/inspect.md) with `python3 tools/sdk.py inspect /path/to/your-mod`. Review missing permissions and imports before proposing changes. Never grant permissions automatically. For a required development profile, add its `--profile` option and examine errors and warnings. Run `python3 tools/sdk.py check /path/to/your-mod`. It validates the package tree and checks direct `L.Module.function(...)` references and declared permissions using a limited static scan. It cannot certify Lua semantics, alias calls, execution phases, grant availability or a live game result. Never run untrusted source as a validation step.

Distinguish source, finished bundle and VM memory. Inspect the selected profile and provide `--bundle FILE` only when an assembled artifact exists. Report the exact measured sizes separately. Keep missing measurements unknown. Never infer memory use from a source or bundle size. When comparing panels, review `resources.stepsMatch`, `repeatedIds`, `peakAdmitted` and `skippedFrames` in the [timeline report](../docs/guides/compose.md).

For a package you wrote or personally reviewed, inspect every source file, local dependency and the SDK runtime first. Use a trusted interpreter. The [simulator](../docs/guides/simulator.md) executes local code with the interpreter's system privileges and provides no sandbox. Only supply `--trusted` after that review. If the code is unfamiliar, stop at static preflight.

The following commands run the checked-in Luau speedometer and render its first frame. Run them from the SDK root after review. For a Lua 5.4 package use its matching interpreter and fixture. Keep output files outside the package.

```sh
python3 tools/simulate.py examples/speedometer --profile hud-v1 --trusted --interpreter luau --fixture fixtures/speedometer.json --out speed.json
python3 tools/render.py speed.json --frame 0 --out speed.svg
```

Compare the trace with expected values. Check events for faults, terminal task results, draw commands and committed settings. A stopped state alone cannot establish success. A script fault can leave a trace and return exit code 3. Use the [graphics guide](../docs/guides/runtime-graphics.md) to interpret placeholder images and approximate typography.

## Deliver the result

Deliver the complete file tree, exact permissions with reasons, controls, supported language and version, unsupported features and a manual test matrix. Include missing grants, missing player, invalidated target, repeated input, stop during pending work, reloading and a second run. Distinguish static checks, simulated observations and pending live tests. Report the fixture, language and interpreter used for any simulation.

## Starter request

> Use the Leonida SDK public beta 0.1.0 with Symbols v1 and the local catalog. Build a Luau road-speed HUD that disappears when the player leaves a vehicle. Use safe-area coordinates, metric units and only read and draw permissions. Supply the manifest, source, permission rationale, preflight result and tests for a lost vehicle, missing permissions and reload. Do not assume a running host.

When targeting HUD v1, restrict all suggestions to [the HUD operation list](../spec/hud-v1.json), read [its limits](../docs/guides/hud.md) and check the package with `python3 tools/sdk.py check --profile hud-v1 <folder>`. Simulator success alone cannot establish compatibility.

For story actions use [the Story v1 profile](../spec/story-v1.json), the [guide](../docs/guides/story.md) and [focused context](../llms-story.txt). Check the package with `python3 tools/sdk.py check --profile story-v1 <folder>`. Roles are separate. A profile describes available names, a manifest requests permissions, the operator grants them and the runtime checks each call. Wait for task results before announcing success. Release temporary overrides on stop, cancellation and ownership changes.
