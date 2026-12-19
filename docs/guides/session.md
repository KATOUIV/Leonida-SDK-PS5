# Test several mods with one controller

Run reviewed Lua 5.4 and Luau packages against one recorded [scenario](../../fixtures/session.json). The session coordinates **controller focus and the 72 shared HUD slots**. Use it when a menu changes another panel’s behavior. For a layout check from existing traces, use [compose](compose.md).

**Only use deterministic, personally reviewed code.** The simulator can execute each package repeatedly with your operating system privileges. There is no sandbox. Inspect all source files, modules, dependencies, the SDK runtime and the interpreters before using `--trusted`. Avoid external effects. For unfamiliar packages, use [static inspection](inspect.md) only.

## Four panels

Run from the SDK root. Pick a fresh output directory outside every mod. Supply the executable paths for the languages you use.

```sh
python3 tools/session.py --trusted --lua lua5.4 --luau luau \
  --fixture fixtures/session.json \
  --mod Position.lua canvas-v2 examples/coordinates \
  --mod Dial.luau controls-v1 examples/dial \
  --mod Vector.luau analog-v1 examples/vector \
  --mod Gauge.luau canvas-v5 examples/gauge \
  --out session-preview --frame 4 --strict
```

Each `--mod` takes a catalog filename, a supported [profile](../../api/compatibility.md) and a package folder. Choose a profile from Canvas v2 onward with a 72-command HUD. The extension must match the entry language. Use unique ASCII filenames as in [compose](compose.md). The simulator checks every package before starting any interpreter. Filename order determines which request gets priority, regardless of argument order.

Open `session-preview/preview.svg`. Frame 4 shows [Dial](../../examples/dial/main.luau) previewing Glacier, [Gauge](../../examples/gauge/main.luau) at 180 km/h and [Coordinates](../../examples/coordinates/main.lua) at X 32.0. [Vector](../../examples/vector/main.luau) hides while input is unavailable to it. Without `--frame`, the preview shows the first frame with the most requested commands.

| Frame | HUD slots | What to check |
|---|---:|---|
| 0 | 62 | All four panels show. Vector reports 35% and 80%. |
| 1 | 62 | Dial requests focus. Other readers still see the opening chord. |
| 2–4 | 49 | Dial receives input. L1 + Up leaves Coordinates visible. |
| 5 | 37 | Cross applies Glacier. Other readers remain masked through this sample. |
| 6 | 62 | Vector returns. Holding L1 + Up produces no new press. |
| 7 | 60 | Releasing and pressing again hides Coordinates. |
| 8 | 32 | Coordinates returns. Leaving the car hides Gauge. |
| 11–12 | 0 then 32 | Suspension removes the HUD. The held shortcut cannot reopen Dial on resume. |
| 13–15 | 48, 31, 61 | Disconnect discards the Orchid preview. Glacier returns on reconnect. |

## Check shortcuts

After review, replay the [shortcut scenario](../../fixtures/shortcuts.json). It runs two Lua and two Luau examples. The map can change even on a tick with no draw. A HUD-only comparison would miss that action.

```sh
python3 tools/session.py --trusted --lua lua5.4 --luau luau \
  --fixture fixtures/shortcuts.json \
  --mod Dial.luau controls-v1 examples/dial \
  --mod Notes.lua map-v1 examples/fieldnotes \
  --mod Hourglass.lua clock-v1 examples/hourglass \
  --mod Watch.luau canvas-v2 examples/stopwatch \
  --out shortcuts-preview --frame 4 --strict --strict-input
```

Expect 15 ticks, 14 frames, a peak of 60 out of 72 commands and an empty `inputConflicts` list. At frame 4 Dial owns input, so the watch and clock temporarily hide their shortcuts.

| Tick | Buttons | Expected observation |
|---|---|---|
| 1 | L1 + L2 + Square | Field Notes requests a flag. Tick 2 confirms it. |
| 3 | L1 + R1 + Square | Dial requests focus. The flag stays put. |
| 5 | L1 + L2 + R1 + Down | Dial owns input. Neither time display acts. |
| 7 | Circle | Dial closes. Other readers recover on tick 8. |
| 9 | L1 + L2 + R1 + Down | The stopwatch resets. Hourglass ignores Down while R1 is held. |
| 11 | L1 + L2 + Down | Hourglass requests one hour. The watch stays unchanged. |
| 13 | L1 + L2 + Circle | Field Notes clears its marker. The player's waypoint remains. |

For a deliberate collision, add `--mod Twin.lua map-v1 examples/fieldnotes` and choose a new output directory. Both copies read Square on tick 1 and Circle on tick 13. Expect exit code 3 with `--strict-input`, including for tick 1 without a draw. The duplicate package ID is intentional in this test.

## Read the evidence

`report.json` includes the [HUD timeline](compose.md) and these fields.

- `inputSamples` uses zero-based tick indices. `route` is the reader with exclusive access for this sample. A null value means no exclusive reader. Check `connected` separately. `accepted` and `denied` count reservation attempts. `reserved` identifies the reservation at tick end, before the next draw. Inspect the trace’s `completion` events for final task results.
- `inputSamples[i].readers` lists each mod whose call to `Input.pressed`, `Input.repeatPressed`, `Input.released` or `Input.held` returned true on that tick. Each method lists unique buttons. `requests` gives the distinct task operations requested by that mod on the same tick, matched by generation and sequence even across reloads. A request can be unrelated to the button. Inspect the source and the completion event before inferring an effect.
- `inputConflicts` lists shared reads by `tick`, `time`, `button`, `edge` and catalog `files`. A `down` event groups presses and repeat pulses. An `up` event groups releases. A single mod counts once per button and edge. Holding a common modifier alone produces no warning. Reads from preliminary replays, failed calls and masked input are excluded. The check cannot detect untested shortcuts, held-only logic, analog thresholds implemented by the mod or game controls.
- `frames[i].inputTick` links a draw to the last sample. The field resets on suspend, resume and reload. Several ticks can occur between draws, including multiple samples at one timestamp.
- `frames[i].focusReleased` names a mod whose pending or active reservation was cleared when its whole panel was skipped for insufficient space. The route for the current tick stays fixed. Other readers can receive the next sample. Empty panels do not trigger this rule. Always implement an explicit close action and a timeout.
- `panels[name].trace` names a separate JSON file with that instance’s events, commands and private simulated store. Inspect traces before sharing them. Use `python3 tools/render.py session-preview/trace-01.json --frame 4 --out dial.svg` to inspect Dial on its own. Individual traces include submitted lists even on skipped frames.
- `passes` and `interpreterRuns` describe offline work. Use `--strict` for overlap warnings, skipped panels and local draw refusals. Use `--strict-input` for shared button events. Either selected check returns 3 after writing the results if it finds an issue. Invalid input, script faults and failures to resolve routing return 1.

## Scope and limits

Use [simulator steps](simulator.md) with at least one tick and draw. Include `start` and `stop`. Suspension and reload apply to the group. A grant list applies to every instance, intersected with its declared permissions. Omit the list to use manifest defaults. Each instance starts with empty private storage. Do not supply `focusTaken` in a snapshot.

The tool freezes every source and replays affected packages until both input decisions and HUD releases agree. It stops after 32 passes or 60 seconds of replay time. Keep combined traces within 32 MiB. Shorten long scenarios if the limit is reached. The two interpreters run in separate processes. The session does not share simulated world changes, storage, marker limits or gameplay leases across packages. It cannot measure hardware performance or verify live support. SDK focus affects only other SDK readers. The game still receives input.

The [verification workflow](../../tools/verify_sessions.py) also runs the same picker in both languages with reversed catalog priority. It checks active and pending focus when the shared HUD is full.

## Symbols and PNGs

The session freezes validated PNGs alongside source code before it starts a script. Its preview embeds the accepted PNGs. Each replay uses the same snapshot. A panel skipped for lack of texture space releases its input reservation just as a panel skipped for command count does.

Each visible button, static blip or image uses one command. Desktop previews use vector controller icons and text labels for map symbols. A frame allows 72 commands, four textures and 4096 source pixels across the mods. Identical pixel data with equal dimensions counts once within a mod and separately across mods. When a panel exceeds a limit the tool skips the entire panel and records `skippedBy` as `commands`, `textures` or `pixels`. Later panels can use the remaining space.
