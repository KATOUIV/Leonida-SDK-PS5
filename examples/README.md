# Example packages

Open [Studio](../api/explorer.html) locally and choose **Examples**. These 21 examples use the 0.1.0 public beta. **Base Menu** is a complete editable controller menu. Find it under **Create a mod → Start with** or choose [its source](base-menu/main.luau).

The recommended Symbols v1 profile supports 20 of the 21 examples. Truce uses the separate Pursuit v1 simulator profile. Run [four panels together](../docs/guides/session.md) to check controller focus and HUD capacity.

## Optional developer checks

Run commands from the SDK root. Static preflight reads the source without executing it.

```sh
python3 tools/sdk.py check examples/base-menu examples/speedometer examples/coordinates examples/waypoint examples/focus examples/settings examples/stopwatch examples/routecard examples/fieldnotes examples/clipmeter examples/splitboard examples/pulse examples/dial examples/studio examples/vector examples/gauge examples/rider examples/compass examples/truce examples/hourglass examples/beacon
python3 tools/sdk.py check --profile notices-v1 examples/beacon
python3 tools/sdk.py check --profile clock-v1 examples/hourglass
python3 tools/sdk.py check --profile pursuit-v1 examples/truce
python3 tools/sdk.py check --profile canvas-v6 examples/compass
python3 tools/sdk.py check --profile rider-v1 examples/rider
python3 tools/sdk.py check --profile canvas-v5 examples/gauge
python3 tools/sdk.py check --profile analog-v1 examples/vector
python3 tools/sdk.py check --profile controls-v1 examples/dial examples/studio
python3 tools/sdk.py check --profile status-v1 examples/pulse
```

| Example and fixture | Permissions | What to inspect |
|---|---|---|
| [Base Menu](base-menu/main.luau) · [controller sequence](../fixtures/base-menu.json) | `graphics.draw`, `input.read`, `input.focus` | On Symbols v1, hold L1 and press R3 with R1 released. Try Header style, Layout, color choices, opacity, smooth scrolling, sounds and Controls. Circle goes back or closes. |
| [Beacon](beacon/main.lua) · [short run](../fixtures/beacon.json) | `input.read`, `graphics.draw`, `hud.notify` | On [Notices v1](../docs/guides/notices.md), hold R1 and tap R3 to start and finish. Frame 8 shows the result above the prompt. |
| [Hourglass](hourglass/main.lua) · [midnight](../fixtures/hourglass.json) | `world.read`, `world.time`, `input.read`, `graphics.draw` | On [Clock v1](../docs/guides/clock.md), L1 + L2 + D-pad Down requests one hour. Expect `00:30:00` in frame 2, `CONFLICT` in frames 5 and 12 and `READ ONLY` in frame 13. |
| [Truce](truce/main.lua) · [cap and clear](../fixtures/truce.json) | `player.read`, `player.wanted`, `input.read`, `graphics.draw` | [Pursuit v1](../docs/guides/pursuit.md) simulates a zero cap in frame 2, a clear in frame 5 and a mission refusal in frame 10. |
| [Compass](compass/main.lua) · [stick directions](../fixtures/compass.json) | `input.read`, `graphics.draw` | [Canvas v6](../docs/guides/canvas-v6.md) rotates a needle. Frame 2 shows `UP RIGHT` at 80% with fixed labels. |
| [Rider](rider/main.lua) · [seat changes](../fixtures/rider.json) | `player.read`, `ped.read`, `graphics.draw` | [Rider v1](../docs/guides/rider.md) shows a driver in frame 1, an unconfirmed seat in frame 2 and a passenger in frame 3. |
| [Gauge](gauge/main.luau) · [drive](../fixtures/gauge.json) | `player.read`, `vehicle.read`, `graphics.draw` | [Canvas v5](../docs/guides/canvas-v5.md) draws a dial. Frame 2 shows 180 km/h. Frame 3 reads 288 with the pointer at 240. |
| [Vector](vector/main.luau) · [controller](../fixtures/vector.json) | `input.read`, `graphics.draw` | [Analog v1](../docs/guides/analog.md) displays two sticks and both triggers. Inspect frames 2, 4 and 6. |
| [Studio](studio/main.luau) · [menu](../fixtures/studio.json) | `input.read`, `input.focus`, `graphics.draw` | On [Controls v1](../docs/guides/controls.md), R1 + L3 opens a session clock editor. Frame 7 previews 90% opacity. Frame 12 keeps the choice. |
| [Dial](dial/main.luau) · [picker](../fixtures/dial.json) | `input.read`, `input.focus`, `graphics.draw` | [Controls v1](../docs/guides/controls.md) routes SDK input during a color choice. Frame 13 shows the preview. Frame 14 times out. |
| [Pulse](pulse/main.luau) · [health and wanted stars](../fixtures/pulse.json) | `player.read`, `graphics.draw` | Use [Status v1](../docs/guides/status.md). Expect `-36 HP` in frame 1. Compare zero health in frame 5 with missing health in frame 10 and missing pursuit data in frame 11. |
| [Split Board](splitboard/main.lua) · [laps](../fixtures/splitboard.json) | `input.read`, `graphics.draw` | [Canvas v4](../docs/guides/canvas-v4.md) shows a scrolling timing board. Frame 2 clips two rows. Frame 8 sets a record. Frame 9 resets the session. |
| [Clip Meter](clipmeter/main.luau) · [cycles](../fixtures/clipmeter.json) | `animation.read`, `player.read`, `graphics.draw` | Select [Motion v1](../docs/guides/motion.md). Frame 2 shows Push-ups at 75%. Frames 4, 6 and 8 should be empty. |
| [Field Notes](fieldnotes/main.lua) · [trip](../fixtures/fieldnotes.json) | `blip.write`, `input.read`, `player.read`, `vehicle.read` | Hold L1 + L2 with R1 released. Use [Map v1](../docs/guides/map.md) or the full simulator. [Preview the map](../docs/guides/map-preview.md) at frame 5 for camp and car, then frame 8 after permission withdrawal. |
| [Route Card](routecard/main.lua) · [trip](../fixtures/routecard.json) | `player.read`, `world.read`, `graphics.draw` | [Canvas v3](../docs/guides/canvas-v3.md) shows horizontal straight-line distance. Frame 2 shows 500 m and 60% CLOSER. Frame 3 resets progress at a different marker, also 500 m away. |
| [Stopwatch](stopwatch/main.luau) · [panel](stopwatch/scripts/panel.luau) · [controls](../fixtures/stopwatch.json) | `graphics.draw`, `input.read` | [Canvas v1](../docs/guides/canvas.md) loads the panel from a local module. L1 + R1 + D-pad Right toggles the timer. L1 + R1 + D-pad Down resets it. |
| [Speedometer](speedometer/main.luau) · [drive](../fixtures/speedometer.json) | `player.read`, `vehicle.read`, `graphics.draw` | Frames 0 and 1 display 036 and 090 km/h. Frames 2 and 3 are empty after permission loss and leaving the vehicle. |
| [Coordinates](coordinates/main.lua) · [toggle](../fixtures/coordinates.json) | `player.read`, `input.read`, `graphics.draw` | Frames 0 and 2 show X 14.0, Y −8.5 and Z 2.0. Two separate L1 + D-pad Up presses hide and restore the readout. Frame 1 is empty. |
| [Focus](focus/main.luau) · [countdown](../fixtures/focus.json) | `input.read`, `graphics.draw`, `world.time` | L1 + R1 + D-pad Left starts a four-second slowdown. The next press releases it early. Verify the countdown and clean removal after permission loss. |
| [Waypoint](waypoint/main.lua) · [controller](../fixtures/waypoint.json) | `input.read`, `world.read`, `player.teleport` | A neutral tick precedes L1 + R1 + L3. Look for one simulated `Player.teleportToWaypoint` completion and the log message `Arrived`. |
| [Settings](settings/main.lua) · [reload](../fixtures/settings.json) | `storage.read`, `storage.write` | Two committed writes take `store.starts` from 7 to 9 across a reload in one run. |

## Run the simulator

**Only execute code you have personally reviewed and trust.** Inspect the package, all local modules and the [runtime](../runtime/) first. The simulator starts your local interpreter with your system privileges. It provides no sandbox. The `--trusted` flag acknowledges your review for the invocation. Substitute the path to your own trusted CLI for `lua5.4` or `luau` if needed.

```sh
python3 tools/simulate.py examples/beacon --profile notices-v1 --trusted --interpreter lua5.4 --fixture fixtures/beacon.json --out beacon.json
python3 tools/simulate.py examples/hourglass --profile clock-v1 --trusted --interpreter lua5.4 --fixture fixtures/hourglass.json --out hourglass.json
python3 tools/render.py hourglass.json --frame 2 --out hourglass.svg
python3 tools/simulate.py examples/truce --profile pursuit-v1 --trusted --interpreter lua5.4 --fixture fixtures/truce.json --out truce.json
python3 tools/render.py truce.json --frame 2 --out truce.svg
python3 tools/simulate.py examples/compass --profile canvas-v6 --trusted --interpreter lua5.4 --fixture fixtures/compass.json --out compass.json
python3 tools/render.py compass.json --frame 2 --out compass.svg
python3 tools/simulate.py examples/rider --profile rider-v1 --trusted --interpreter lua5.4 --fixture fixtures/rider.json --out rider.json
python3 tools/render.py rider.json --frame 3 --out rider.svg
python3 tools/simulate.py examples/gauge --profile canvas-v5 --trusted --interpreter luau --fixture fixtures/gauge.json --out gauge.json
python3 tools/render.py gauge.json --frame 2 --out gauge.svg
python3 tools/simulate.py examples/vector --profile analog-v1 --trusted --interpreter luau --fixture fixtures/vector.json --out vector.json
python3 tools/render.py vector.json --frame 2 --out vector.svg
python3 tools/simulate.py examples/studio --profile controls-v1 --trusted --interpreter luau --fixture fixtures/studio.json --out studio.json
python3 tools/render.py studio.json --frame 7 --out studio.svg
python3 tools/simulate.py examples/dial --profile controls-v1 --trusted --interpreter luau --fixture fixtures/dial.json --out dial.json
python3 tools/simulate.py examples/pulse --profile status-v1 --trusted --interpreter luau --fixture fixtures/pulse.json --out pulse.json
python3 tools/render.py pulse.json --frame 1 --out pulse.svg
python3 tools/simulate.py examples/speedometer --profile hud-v1 --trusted --interpreter luau --fixture fixtures/speedometer.json --out speed.json
python3 tools/render.py speed.json --frame 0 --out speed.svg
python3 tools/simulate.py examples/coordinates --profile hud-v1 --trusted --interpreter lua5.4 --fixture fixtures/coordinates.json --out position.json
python3 tools/render.py position.json --frame 2 --out position.svg
python3 tools/simulate.py examples/waypoint --profile story-v1 --trusted --interpreter lua5.4 --fixture fixtures/waypoint.json --out trip.json
python3 tools/simulate.py examples/settings --profile settings-v1 --trusted --interpreter lua5.4 --fixture fixtures/settings.json --out counter.json
```

Read [the simulator guide](../docs/guides/simulator.md) for trace fields and error codes and [the gameplay guide](../docs/guides/runtime-gameplay.md) for simulated actions. [The SVG guide](../docs/guides/runtime-graphics.md) explains logical coordinates and rendering limits.

## Try a negative case

Copy a fixture to another location and pass its path to `--fixture`. Try removing `graphics.draw` from every grant list to keep the speedometer hidden, setting `world.waypoint` to `false` to skip the trip, or removing `storage.write` to keep the initial counter at 7.

The simulator registers 221 proposed operations. Each example assumes the specific operations it uses are available. For hosts with partial support, check `L.SDK.supports` and use `L.SDK.has` to inspect grants separately. Simulation covers only the supplied model and inputs. Leonida Menu is supplied separately for in-game use.
