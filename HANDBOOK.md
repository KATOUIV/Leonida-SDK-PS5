# Leonida SDK developer handbook

[SDK overview](README.md) · [SDK license](LICENSE.md) · [First mod](docs/guides/start.md)

**Public beta 0.1.0 · Lua 5.4 and Luau · PS5 story mode**

Open [Leonida SDK Studio](api/explorer.html) in a browser from your unpacked SDK folder. You can edit, save and export a single-file mod without a terminal, Python or a game installation.

## Make your first menu

1. In Studio, open **Examples**, choose **Base Menu** and select **Edit a copy**. Read the [Luau starter](examples/base-menu/main.luau) and try changing the label `Header art` to `Skyline`. For a simpler drawing example, try [Hello HUD](docs/guides/start.md).
2. Choose **Save project** to keep an editable ZIP. Use **Open project** to return to it later.
3. Choose **Export for PS5**, review the requested actions and approve only those you understand. Unzip the download and follow the [installation steps](docs/guides/export.md#load-on-a-compatible-host). Keep the script and its matching `.grant` together.
4. Start the script in story mode and close the loader menu. To open Base Menu, hold **L1** and press **R3** with **R1 released**. Move with Up and Down, select with Cross and go back with Circle. The game still receives controller input.

**Game requirements.** The target is GTA VI 1.0.2.1 on PS5 in single-player story mode. Install Leonida Menu v0.7.1 with Lua4u v13 separately. The [Symbols v1](docs/guides/game-symbols.md) profile declares **119 operations**, 19 permissions and [51 typed native adapters](docs/guides/directory.md). Check availability on the target host. The API is experimental.

The desktop simulator registers **221 operations in 33 modules**. A simulation tests the inputs you supply. It cannot confirm game behaviour. [Pursuit v1](docs/guides/pursuit.md) is simulation only.

For multi-file projects, custom PNGs or byte-for-byte export verification, use the [Python 3.10+ tools](docs/guides/export.md). The remaining command examples run from the SDK folder.

You can share free mods under the [SDK license](LICENSE.md). Preserve SDK notices and keep local approvals private. The Community License prohibits paid mods and separate SDK distribution.

[First mod](docs/guides/start.md) · [SDK Studio](api/explorer.html) · [Examples](examples/README.md) · [Profile comparison](api/compatibility.md) · [Simulator](docs/guides/simulator.md) · [SVG preview](docs/guides/runtime-graphics.md) · [Combine panels](docs/guides/compose.md) · [Test shared input](docs/guides/session.md) · [AI guide](ai/AUTHORING.md)

Use the [shared shortcut test](docs/guides/session.md#check-shortcuts) to see which Lua and Luau mods read the same button on a tick. The optional `--strict-input` check also catches shared presses between draws.

See the [creator inventory](api/creator.md) for available operations, symbols, button names, discovery aliases and animation presets in Notices v1. Use [loops and timers](docs/guides/loops.md) for recurring jobs and [Studio](examples/studio/main.luau) for an interactive Luau panel.

[Game buttons and blips](docs/guides/game-symbols.md) · [Portable symbols, map sprites and PNG](docs/guides/symbols.md) · [Native directory and typed modules](docs/guides/directory.md)

Try [Atlas](samples/atlas/main.lua) with [Textures v1](docs/guides/textures.md) for a PNG, controller prompts, a clock and a custom map marker in one Lua package. The [fixture](fixtures/atlas.json) covers placement, changing the symbol and cleanup.

## Create a project with Python

Create an entry and a manifest in a new folder. Choose your own package ID and author name. Use `--language lua` for Lua 5.4. Omit `--template hud` to begin with a startup log and zero permissions.

```sh
python3 tools/sdk.py init ../HelloPanel --id org.example.hello --name "Hello Panel" --author "Example Studio" --language luau --template hud --profile hud-v1
python3 tools/sdk.py inspect ../HelloPanel --profile hud-v1
```

[Create your first mod](docs/guides/create.md) covers the preview, reproducible source ZIP and verification against local files. These tools run offline.

## Match editor suggestions and AI context to your mod

Choose a development profile and optionally restrict it to a package's declared permissions. The [editor guide](docs/guides/editors.md) covers LuaLS, Luau and focused JSON for AI tools.

```sh
python3 tools/sdk.py types --profile rider-v1 --package examples/rider --out build/rider-editor
python3 tools/sdk.py context --profile rider-v1 --package examples/rider --operation Player.seat --operation Ped.isRagdoll
```

Keep the generated folder outside the mod. Use a new destination when the profile or manifest changes. Runtime permission checks still apply.

For a complete project, [check the entry and every local module](docs/guides/editors.md#check-a-lua-54-package) without running the mod. Use a local Lua 5.4 compiler for syntax and direct SDK call checks, or a Luau analyzer for strict type checking.

```sh
python3 tools/typecheck.py examples/rider --profile rider-v1 --luac luac5.4
python3 tools/typecheck.py examples/stopwatch --profile canvas-v1 --analyzer luau-analyze
```

## Port an existing script

Search the [offline explorer](api/explorer.html) for `GET_ENTITY_SPEED` or `ped:heal`. It shows a suggested typed operation, related steps and profile availability. The [migration guide](docs/guides/migration.md) covers static source reports. See the [symbolic index](api/migration.md) or its [JSON equivalent](api/migration.json). Matching a spelling never grants access.

```sh
python3 tools/sdk.py native GET_ENTITY_SPEED --profile canvas-v4
python3 tools/sdk.py native GET_ENTITY_HEALTH --profile status-v1
python3 tools/sdk.py migrate old.lua --profile canvas-v4
python3 tools/sdk.py migrate init.luau --framework gta6 --profile canvas-v4
python3 tools/sdk.py port init.luau panel.luau --framework gta6 --profile canvas-v6 --context
```

[Plan a multi-file port](docs/guides/migration.md#plan-a-multi-file-port) to compare profiles, locate unsupported calls and prepare focused AI context. Add `--package` with the target folder to restrict suggestions to declared permissions.

## Check a package without executing it

Use Python 3.10+ and the standard library from the SDK root. The static workflow needs no interpreter for mods, network access or game installation.

```sh
python3 tools/sdk.py inspect examples/routecard --profile canvas-v3
python3 tools/sdk.py inspect examples/pulse --profile status-v1
python3 tools/sdk.py find speed
python3 tools/sdk.py show Vehicle.speed
python3 tools/sdk.py check examples/speedometer examples/coordinates examples/waypoint examples/settings
python3 tools/check.py
```

[Inspect a package](docs/guides/inspect.md) to compare profiles, review permission use and follow local imports. This produces JSON without running mod code.

The inspector reports the exact size of the source tree. With a profile and an existing assembled file, add `--bundle path/to/mod.lua` or the matching `.luau` file to check its byte limit and SHA-256. Only a running host can measure interpreter memory.

Open [the API explorer](api/explorer.html) locally and press `/` to search. Try `Draw.rect`, `Vehicle.speed` or `Task.result`. Each declaration lists its parameters, phases, permissions and errors.

For a vehicle-based example, copy [the speedometer](examples/speedometer/) outside this repository. Change its manifest ID, name and author. Move the panel in `main.luau` and check the folder with `python3 tools/sdk.py check /path/to/your-mod`. Preflight checks package structure, the manifest and a subset of direct calls spelled `L.Module.function(...)`. Aliases, dynamic calls, syntax and runtime behaviour need additional verification.

## Run a reviewed mod and draw a frame

**The simulator has no sandbox.** It runs a local interpreter with your operating system privileges. Review every source file in the package, its local modules and the [runtime](runtime/) yourself. Use an interpreter you trust. Use only static checks for unfamiliar code. The `--trusted` flag confirms your review for this invocation.

For [Road speed](examples/speedometer/main.luau), use a local Luau CLI. Substitute its path for `luau` if needed. Keep both output files outside the package.

```sh
python3 tools/simulate.py examples/speedometer --profile hud-v1 --trusted --interpreter luau --fixture fixtures/speedometer.json --out speed.json
python3 tools/render.py speed.json --frame 0 --out speed.svg
```

Open `speed.svg` locally. Expect **036 km/h**. Render frame 1 for **090 km/h**. The next two frames are empty after a permission change and after leaving the vehicle. Inspect `events` for script faults even if the final state is `stopped`. The [simulator guide](docs/guides/simulator.md) also covers Lua 5.4, fixture syntax, trace fields and exit codes.

For an interactive Lua 5.4 example, try [Coordinates](examples/coordinates/main.lua). Its [fixture](fixtures/coordinates.json) toggles the readout off and on with L1 + D-pad Up. The [example commands](examples/README.md) include a preview of the restored frame.

The SDK records 2D commands and previews them as SVG. Text uses approximate metrics. Pass `--assets` to render real PNGs in place of placeholders. Gameplay operations use synthetic state. SDK permissions govern calls into this model. They cannot isolate code from the computer. Existing scripts written for other hosts may require a port.

[Field Notes](docs/guides/map-preview.md) demonstrates how to mark a campsite and track a moving vehicle on a separate map preview. Try [Map v1](docs/guides/map.md) or the full simulator.

## Target a smaller API

For read-only overlays, check the [experimental HUD v1 profile](docs/guides/hud.md). Run `python3 tools/sdk.py check --profile hud-v1 examples/speedometer examples/coordinates` to flag unsupported direct calls and permissions. For AI-assisted overlays, attach [the focused HUD context](llms-hud.txt) with just the allowed functions and two examples. Its [machine-readable list](spec/hud-v1.json) contains 44 operations.

For gameplay, [Story v1](docs/guides/story.md) adds requests, cancellation and ownership to the overlay profile. It exposes 59 operations. Start with [Focus](examples/focus/main.luau) for an effect that switches off automatically. Give a coding assistant [the Story v1 reference](llms-story.txt) when targeting this profile. Use `python3 tools/sdk.py check --profile story-v1 examples/waypoint examples/focus` before testing.

For custom panels built from local modules, use [Canvas v2](docs/guides/canvas-v2.md). Its 65 operations include gradients, borders, axis-aligned lines and local transforms. The [stopwatch](examples/stopwatch/) separates timekeeping from display. Run `python3 tools/sdk.py check --profile canvas-v2 examples/stopwatch` and give a coding assistant [the Canvas v2 reference](llms-canvas-v2.txt).

Canvas v2 targets up to 16 simultaneous scripts, 16 MiB per interpreter, a 1 MiB assembled package and 72 drawing commands shared by the overlays. Each source file in a package can use up to 128 KiB. [Canvas v1](docs/guides/canvas.md) stays available for earlier hosts. Choose the profile that matches the target and keep that choice for both preflight and simulation.

[Experimental Canvas v3](docs/guides/canvas-v3.md) adds text measurement, multiline labels, filled circles and horizontal or vertical paths. Its 68 operations use the same permissions and frame budget as Canvas v2. Try the [Route Card](examples/routecard/) and use [the Canvas v3 reference for AI](llms-canvas-v3.txt).

[Settings v1](docs/guides/settings.md) adds four storage operations to Canvas v3 for a total of 72. [Try the counter](examples/settings/) or give your assistant [the Settings reference](llms-settings.txt). The simulator keeps changes only for the current run.

[Map v1](docs/guides/map.md) adds four marker operations and vehicle conversion for a total of 77. A package can own 24 markers within a shared limit of 48. See [the Map AI reference](llms-map.txt) for restrictions on labels, colors and tracking. Game validation is pending.

[Motion v1](docs/guides/motion.md) extends Map v1 to 82 operations. [Clip Meter](examples/clipmeter/) reads the active full-body preset and displays progress. Its [AI reference](llms-motion.txt) includes the 40 logical preset names. This target provides read-only animation data.

[Canvas v4](docs/guides/canvas-v4.md) includes 88 operations. Build custom scrolling panels using five layout helpers and a drawing clip. [Split Board](examples/splitboard/) shows manual lap timing, history and a session record. See [the Canvas v4 AI reference](llms-canvas-v4.txt) for exact limits.

[Status v1](docs/guides/status.md) extends Canvas v4 with 11 reads for the local character and their current vehicle. Its [99 operations](spec/status-v1.json) keep the same budgets. [Pulse](examples/pulse/main.luau) displays health and wanted stars, including gaps in the readings. Its only permissions are `player.read` and `graphics.draw`. The [Status AI reference](llms-status.txt) includes 29 symbolic aliases for discovery. Game verification is pending.

[Controls v1](docs/guides/controls.md) adds exclusive input routing among SDK mods for a total of 101 operations. [Dial](examples/dial/main.luau) uses a temporary focus lease for its five-color picker. Game and system controls stay active. See the [Controls AI reference](llms-controls.txt). Live verification is pending.

[Analog v1](docs/guides/analog.md) exposes both sticks and trigger travel, bringing the profile to 103 operations. [Vector](examples/vector/main.luau) displays them without taking focus. See the [AI reference](llms-analog.txt). Live tests are pending.

[Canvas v5](docs/guides/canvas-v5.md) adds arcs, convex fills and diagonal paths. [Gauge](examples/gauge/main.luau) uses 30 commands at 180 km/h. The [AI reference](llms-canvas-v5.txt) covers all 105 operations. Live verification is pending.

[Rider v1](docs/guides/rider.md) adds three seat and ragdoll reads for the local character. The [Rider example](examples/rider/main.lua) handles seat changes and unavailable data. See the [AI reference](llms-rider.txt) for all 108 operations. Live tests are pending.

[Canvas v6](docs/guides/canvas-v6.md) adds clockwise rotation around a local pivot. [Compass](examples/compass/main.lua) turns a needle with the left stick and keeps the labels upright. The [AI reference](llms-canvas-v6.txt) covers all 109 operations. Live tests are pending.

Canvas v6 has two separate experimental extensions. Clock v1 adds clock changes. Pursuit v1 models pursuit controls in the simulator only.

[Pursuit v1](docs/guides/pursuit.md) separates a temporary star cap from a one-time clear. [Truce](examples/truce/main.lua) demonstrates both actions, refusal and cleanup in simulation. Its [AI reference](llms-pursuit.txt) covers 111 operations. This profile cannot be exported.

[Clock v1](docs/guides/clock.md) adds a one-time clock advance. [Hourglass](examples/hourglass/main.lua) requests one hour and shows the result across midnight in the local simulator. Its [AI reference](llms-clock.txt) covers 110 operations and 17 permissions. Game verification is pending.

[Notices v1](docs/guides/notices.md) extends Clock v1 with queued messages and an editable prompt. [Beacon](examples/beacon/main.lua) shows a timer result. Its [AI reference](llms-notices.txt) lists 113 operations and 18 permissions. The example has a limited story-mode test. The complete profile is experimental.

To see how overlays fit together, [combine saved frames](docs/guides/compose.md). The offline compositor previews up to 16 panels in one SVG, reports skipped panels and flags possible overlap. It reads JSON traces without executing the mods.

## Documentation

| Need | Start here |
|---|---|
| Package structure, settings and reload | [Package contract](docs/design/packages.md) · [Manifest schema](schemas/manifest.schema.json) |
| Drawing, controller input, focus and resources | [Drawing contract](docs/design/graphics.md) · [Runtime graphics](docs/guides/runtime-graphics.md) |
| Actors, vehicles, cameras, audio, animation, physics and world effects | [Gameplay contract](docs/design/gameplay.md) · [Simulation guide](docs/guides/runtime-gameplay.md) |
| Identity, availability and public game features | [Coverage policy](docs/design/native-surface.md) |
| Functions, records and editor support | [API index](api/README.md) · [Catalog](api/catalog.json) · [Types](api/types.md) · [Editors](docs/guides/editors.md) |
| Working with a coding assistant | [Instructions](ai/AUTHORING.md) · [Short context](llms.txt) · [Full context](llms-full.txt) |
| Host requirements and evidence | [Architecture](docs/design/architecture.md) · [Delivery plan](docs/design/delivery.md) |
| Contributing | [Workflow](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) |

## Maintaining the SDK

Edit `spec/modules/*.json` and `spec/profile.json` using the [format guide](spec/FORMAT.md). Run `python3 tools/build.py` to regenerate the references, types and AI context, then `python3 tools/check.py` to verify the outputs, packages and Python tests.

After reviewing the [starter templates](templates/), [runtime suites](tests/runtime/), the [21 examples](examples/README.md) and everything they load, run all checks with trusted interpreters. This command executes code with your account privileges.

```sh
python3 tools/verify_runtime.py --trusted --lua lua5.4 --luau luau
```

The workflow also runs the [smaller example probes](tests/probe.py), import tests and a comparison of both HUDs under the full and restricted API. Report desktop results separately from observations on a specific game and host build.
