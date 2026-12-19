# Preview a package offline

The developer simulator runs one reviewed Lua 5.4 or Luau package against recorded input you supply as JSON. It produces a JSON trace with events, settings and draw commands. No game, controller, network or platform adapter is involved. Use `--profile symbols-v1` to exercise the API limits of the default export profile. A trace describes the simulated inputs and outcomes only.

**Use only code you have reviewed and trust.** The simulator launches a local interpreter with your operating system privileges. It provides no sandbox. A package, local module or interpreter can access your computer. Inspect every source file and the SDK runtime first. For an unfamiliar package, use only the static command below. It reads source without executing it.

```sh
python3 tools/sdk.py check examples/settings --profile settings-v1
python3 tools/sdk.py check --profile rider-v1 examples/rider
python3 tools/sdk.py check --profile canvas-v5 examples/gauge
python3 tools/sdk.py check --profile analog-v1 examples/vector
python3 tools/sdk.py check --profile controls-v1 examples/dial
python3 tools/sdk.py check --profile status-v1 examples/pulse
```

For coordinated input routing across multiple packages, see [shared input sessions](session.md).

## Run the examples

Use Python 3.10+ and a trusted local Lua 5.4 or Luau interpreter. The Python tool uses the standard library. Run from the SDK root. Replace the interpreter names below with absolute executable paths if they are outside your PATH. On Windows, use `py -3` in place of `python3` and supply a native `.exe`. Quote paths containing spaces.

```sh
python3 tools/simulate.py examples/rider --profile rider-v1 --trusted --interpreter lua5.4 --fixture fixtures/rider.json --out rider.json
python3 tools/render.py rider.json --frame 3 --out rider.svg
python3 tools/simulate.py examples/gauge --profile canvas-v5 --trusted --interpreter luau --fixture fixtures/gauge.json --out gauge.json
python3 tools/render.py gauge.json --frame 2 --out gauge.svg
python3 tools/simulate.py examples/vector --profile analog-v1 --trusted --interpreter luau --fixture fixtures/vector.json --out vector.json
python3 tools/render.py vector.json --frame 2 --out vector.svg
python3 tools/simulate.py examples/dial --profile controls-v1 --trusted --interpreter luau --fixture fixtures/dial.json --out dial.json
python3 tools/simulate.py examples/pulse --profile status-v1 --trusted --interpreter luau --fixture fixtures/pulse.json --out pulse.json
python3 tools/simulate.py examples/settings --profile settings-v1 --trusted --interpreter lua5.4 --fixture fixtures/settings.json --out counter.json
python3 tools/simulate.py examples/waypoint --profile story-v1 --trusted --interpreter lua5.4 --fixture fixtures/waypoint.json --out trip.json
python3 tools/simulate.py examples/speedometer --profile hud-v1 --trusted --interpreter luau --fixture fixtures/speedometer.json --out speed.json
```

| Package | Inspect in the trace |
| --- | --- |
| [Rider](../../examples/rider/) | [Rider v1](rider.md) distinguishes a confirmed seat from a missing reading. In the [scenario](../../fixtures/rider.json) frame 4 shows passenger 2 with no ragdoll observation. |
| [Gauge](../../examples/gauge/) | [Canvas v5](canvas-v5.md) draws a dial for the [drive](../../fixtures/gauge.json). Inspect the pointer in frames 2 and 3. Frames 4, 6 and 8 are empty. |
| [Vector](../../examples/vector/) | [Analog v1](analog.md) uses [continuous input](../../fixtures/vector.json). Look for 35% and 80% in frame 2, then empty frames 4 and 6. |
| [Dial](../../examples/dial/) | Select [Controls v1](controls.md). The [picker fixture](../../fixtures/dial.json) exercises requests, cancellation, pause, loss of input, grant withdrawal and timeout. |
| [Pulse](../../examples/pulse/) | Select [Status v1](status.md) and [the health fixture](../../fixtures/pulse.json). Look for `-36 HP` in frame 1. In frames 10 and 11 only one reading is available at a time. |
| [Coordinates](../../examples/coordinates/) | The [controller fixture](../../fixtures/coordinates.json) hides the panel in frame 1 and restores it in frame 2. |
| [Focus](../../examples/focus/) | Use [Story v1](story.md) and the [countdown fixture](../../fixtures/focus.json). Check that a second press releases the temporary effect. |
| [Split Board](../../examples/splitboard/) | Select [Canvas v4](canvas-v4.md) for [manual lap timing](../../fixtures/splitboard.json). Compare the first complete history with the partial scroll in frame 2. |
| [Clip Meter](../../examples/clipmeter/) | Select [Motion v1](motion.md) for [the progress fixture](../../fixtures/clipmeter.json). A missing or false `player.animation` clears the current reading. |
| [Settings](../../examples/settings/) | [Settings v1](settings.md) supports this package. The [fixture](../../fixtures/settings.json) seeds `starts` at 7. A completed save, reload and second save should leave `store.starts` at 9. |
| [Waypoint](../../examples/waypoint/) | A [neutral input sample](../../fixtures/waypoint.json) precedes a single L1 + R1 + L3 press. Check for one simulated movement and the eventual completion message. |
| [Field Notes](../../examples/fieldnotes/) | [Nine snapshots](../../fixtures/fieldnotes.json) cover marker placement, movement, styling, vehicle tracking and cleanup. Use the [map preview](map-preview.md) with [Map v1](map.md) or the full simulator. |
| [Route Card](../../examples/routecard/) | [Seven snapshots](../../fixtures/routecard.json) exercise marker changes, distance and arrival. Run with `--profile canvas-v3` and inspect frame 2. |
| [Stopwatch](../../examples/stopwatch/) | The [controller fixture](../../fixtures/stopwatch.json) starts, pauses, resumes and resets the panel. Run with `--profile canvas-v1` for six frames of 24 commands each. Inspect frame 1 at 00:01:23.45. |
| [Speedometer](../../examples/speedometer/) | The [drive](../../fixtures/speedometer.json) starts at 10 m/s and changes to 25 m/s. Expect `036 km/h` and `090 km/h`, followed by empty frames when a permission disappears and when the player leaves the vehicle. |

The argument `--trusted` confirms your review for this invocation. The driver always runs package preflight first. It includes local sources as functions keyed by package-relative paths. The runtime resolves `require("@leonida/sdk")` and the [local module paths](../design/packages.md#source-and-dependencies). Every module is parsed, even an unused one. CLI syntax errors can refer to line numbers in the combined temporary script.

Choose Lua 5.4 for `main.lua` and Luau for `main.luau`. Lua 5.5 can preview a Lua package with a compatibility warning. Check the same package again on Lua 5.4 before drawing conclusions. The driver never downloads or selects an interpreter automatically.

Omit `--fixture` for the [default drive](../../fixtures/default.json). Omit `--out` for UTF-8 JSON on standard output. Use a separate `.json` output path outside the package. An existing output file is replaced after a successful run. Keep diagnostic messages on the SDK log channel with `L.Debug.log`. Printing from package code mixes extra output into the trace and causes the driver to fail.

## Write a reproducible fixture

Begin with one `start` and end with one `stop`. Use `reload` between generations. Set tick and draw times in integer milliseconds. Time may stay equal between steps and must never decrease. The clock comes from this sequence, so repeating the same fixture lets you compare the same moments. Code that reads external state or depends on unordered table traversal can still produce different results.

```json
{
  "grants": ["player.read", "vehicle.read", "graphics.draw"],
  "steps": [
    {"op":"start"},
    {"op":"tick","time":0,"snapshot":{
      "player":{"id":"p1","position":{"x":0,"y":0,"z":2},"vehicle":"v1","seat":0},
      "vehicles":{"v1":{"speed":15}}
    }},
    {"op":"draw","time":16,"width":1280,"height":720},
    {"op":"stop"}
  ]
}
```

Top-level `grants` defaults to all permissions declared by the package. Supply an empty list to deny all optional capabilities. Every grant must occur in the manifest and can appear only once. An optional `store` object seeds private settings for this invocation. A simulated reload keeps committed values. Separate invocations start over from the fixture. The input file stays unchanged.

| Step | Fields and effect |
| --- | --- |
| `start` | Load the entry and run startup handlers. |
| `tick` | Supply `time` and an optional `snapshot` object. Allow a later tick for pending operations. |
| `draw` | Supply `time`, `width` and `height`. Dimensions are integers from 1 through 8,192 pixels. |
| `grants` | Supply a replacement `grants` array. Use this to test revocation. |
| `suspend`, `resume` | Pause and resume dispatch. Start with neutral controls on resume before testing fresh presses. |
| `reload` | Re-evaluate the same source with fresh module state and committed settings. |
| `stop` | Finish the run. The default reason is `stopped`. |

For world changes, update the relevant named field. Vehicle speeds use metres per second. A player references the matching key in `vehicles`. Use `player.vehicle: false` to leave the vehicle or `world.waypoint: false` to clear the destination. Supply `input.buttons` as an object mapping button names to booleans. A held button needs a release before a fresh press. For layout tests, set `snapshot.safeArea` to a rectangle with `x`, `y`, `width` and `height`. Use a logical height of 1,080 and a width proportional to the viewport aspect ratio. A 1,280 × 720 output frame uses a 1,920 × 1,080 logical canvas.

For [Status v1](status.md), provide `player.id`, `health`, `maxHealth`, `wanted` and `maxWanted` together in the player object for a complete sample. Use `player: false` to test a missing character. Compare a measured zero with an absent pair of fields. `Player.vitals()` and `Player.pursuit()` provide separate readings. The profile omits armour and the active and searching flags.

Use UTF-8 JSON without duplicate keys, nulls or non-finite numbers. Use a string for an exact integer outside the range from −9,007,199,254,740,991 through 9,007,199,254,740,991. Empty JSON arrays and objects both become empty Lua tables. A fixture may contain up to 1 MiB, 1,024 steps and 24 levels of nesting. Storage values also follow the [private settings limits](../design/packages.md#private-settings).

## Read results and failures

When you select a target with `--profile`, the trace records it in `profile`. The trace includes `id`, `language`, `supported`, `state`, `events`, `frames` and `store`. Each frame contains `time`, `width`, `height` and an ordered `commands` array for a renderer. Inspect the event stream for errors and distinguish the operations listed under `supported` from all catalogued operations in the [catalog](../../api/catalog.json). The simulator reads PNG metadata and font file sizes. It does not decode images, validate font outlines or measure real display performance. The separate [PNG renderer](symbols.md#use-your-own-png) can decode and embed real images.

Exit code 1 indicates an input, interpreter or trace error. Code 2 indicates incorrect command-line arguments. A script fault can still produce a valid trace. In this case the driver writes the result, reports the failing phase and message on standard error, and returns code 3. Inspect the event history even if the final state is `stopped`. The wall-clock limit for the interpreter defaults to five seconds. Choose a positive value up to 30 with `--timeout`. Combined interpreter output is capped at 8 MiB. These limits apply to an ordinary development run. They cannot isolate untrusted code, bound all memory or supervise child processes started by a package. A real host still needs independent enforcement of its per-phase budgets.


Each trace includes `stepsSha256`. The simulator hashes the fixture's parsed `steps` array as compact JSON with sorted object keys using the Python JSON encoder's default escaping. A missing tick snapshot becomes an empty object before hashing. Spacing and key order in the file do not matter. Initial grants and stored values are outside this array. The [compositor](compose.md#check-a-group-of-mods) uses the digest to compare scenarios.

## Draw counters

Every recorded draw has a `hud` object. Check it even when the mod ignores a returned error. Counters start at zero on each draw, including draws requested during suspension.

| Field | What it counts |
|---|---|
| `charged` | Commands accepted against the mod's local limit before clipping. |
| `culled` | Accepted commands removed by panel clipping. Subtract this count from `charged` to get the length of `commands`. |
| `glyphs`, `points`, `measurements` | Accepted glyphs, geometry points and explicit font measurements during this draw. |
| `rejectedCalls`, `rejectedCommands` | Display list quota refusals and the command cost of those calls. A four-sided outline can add one refusal and four rejected commands. |
| `firstReject` | Present on refusal. Identifies the operation, first limiting resource, prior charge and requested batch cost. |

These counters cover command, point and glyph budgets. Inspect errors returned to the mod separately for invalid arguments, excess text length, stack or measurement limits and permission failures. Use the [shared display report](compose.md#check-every-draw) to see which complete panels fit after clipping and alpha rounding.

## Check the local import loader

Normal Python test discovery never executes package code. After reviewing [the optional probes](../../tests/test_simulate.py), the SDK runtime and your interpreter, run these additional tests to cover nested imports, caching, absent modules, cycles, invalid parent paths and missing return values.

```sh
python3 tests/test_simulate.py --trusted --language lua --interpreter lua5.4
python3 tests/test_simulate.py --trusted --language luau --interpreter luau
```
