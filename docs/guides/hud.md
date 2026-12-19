# HUD v1 developer profile

**Experimental profile · public beta 0.1.0 · PS5 story mode.** HUD v1 limits read-only overlays to [44 declared operations](../../spec/hud-v1.json). By default the desktop simulator exposes all 221 operations. Select `--profile hud-v1` to exercise these limits.

Run these checks without executing the packages.

```sh
python3 tools/sdk.py check --profile hud-v1 examples/speedometer examples/coordinates
python3 tools/sdk.py show Draw.text
```

Use one `main.lua` or `main.luau` and its manifest. Import only `@leonida/sdk`. Use direct calls spelled `L.Module.function(...)` so preflight can see them. Dynamic access, aliases and values such as text length still require review. The development adapter accepts reviewed source only. The profile does not certify third-party code.

| Area | Available behaviour |
|---|---|
| Observation | Player position, current vehicle reference and current vehicle speed in metres per second. Reacquire the vehicle each tick. |
| Controller | Digital buttons, held time, edges and repeat. The game still receives the buttons. Short presses between samples may be missed. |
| Drawing | Rounded rectangles and one line of UTF-8 text per command. Use only `size` in the text style. Maximum 79 bytes per line. Use layers and opacity. |
| Layout | Virtual 1920 × 1080 with a fixed 60 × 45 inset on each side in the example fixtures. The display has a shared limit of 48 commands. Keep overlays small. |
| Lifecycle | Start, tick, draw, timers and subscription removal. A stop discards the display list. This profile has no user stop callback. |
| Permissions | Request only the necessary subset of `player.read`, `vehicle.read`, `graphics.draw` and `input.read`. |

Use [Road speed](../../examples/speedometer/main.luau) for vehicle numbers and [Position HUD](../../examples/coordinates/main.lua) for controller input. The [waypoint](../../examples/waypoint/main.lua) and [settings](../../examples/settings/main.lua) examples require the broader simulator. No game writes, files, raw calls, custom textures, font files or local script modules are exposed through this profile.

## Preview only the HUD API

After reviewing the SDK runtime, package and interpreter, run the following command using your local Luau CLI. The simulator has no sandbox.

```sh
python3 tools/simulate.py examples/speedometer --profile hud-v1 --trusted --interpreter luau --fixture fixtures/speedometer.json --out hud.json
python3 tools/render.py hud.json --frame 1 --out hud.svg
```

The trace should list 44 supported names and the second frame should read 090 km/h. This mode restricts the registered operations, text options and recording budget. It still uses the simulated world and desktop interpreter. Real controller sampling, display composition across mods and platform budgets require hardware testing.
