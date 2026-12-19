# Preview a mod's graphics offline

The developer simulator runs reviewed Lua or Luau locally. It records a display list for each draw step. The SVG tool previews one list using Python 3.10+ and the standard library. The [drawing contract](../design/graphics.md) describes the full graphics API. Use the [profile comparison](../../api/compatibility.md) to check which operations your target declares. The preview does not require a game, a console or a network connection.

## Preview the speedometer

Read the [example package](../../examples/speedometer/) and [fixture](../../fixtures/speedometer.json) before running them. The simulator executes code with the privileges of your selected interpreter. Use `--trusted` only after reviewing the package and interpreter. You can render an existing trace without running Lua.

From the SDK root, with the Luau CLI on your PATH, run the following commands. Write output outside the mod package.

```sh
python3 tools/simulate.py examples/speedometer --fixture fixtures/speedometer.json --interpreter luau --trusted --out trace.json
python3 tools/render.py trace.json --out speed.svg
python3 tools/render.py trace.json --frame 1 --out faster.svg
```

Open each SVG locally. The first frame displays **036 km/h**, the second **090 km/h**. The meter grows with speed. The third frame is empty after the read permission is revoked. The fourth remains empty because the player is on foot. Use frame numbers 0 through 3. Without `--out`, the SVG goes to standard output. Without `--frame`, the renderer selects frame 0. A transparent background lets the output serve as an overlay mockup.

## Supply a snapshot

A fixture consists of a start, simulation ticks, draw requests and a stop. A controller needs a neutral first tick to see subsequent presses. This example fixture drives a mod that observes a directional button and a trigger.

```json
{
  "steps": [
    {"op":"start"},
    {"op":"tick","time":0,"snapshot":{"input":{"buttons":{}}}},
    {"op":"tick","time":20,"snapshot":{
      "safeArea":{"x":60,"y":45,"width":1800,"height":990},
      "input":{
        "available":true,
        "buttons":{"dpadRight":true},
        "left":{"x":0.6,"y":0},
        "right":{"x":0,"y":0},
        "l2":0,
        "r2":0.7
      }
    }},
    {"op":"draw","time":25,"width":1280,"height":720},
    {"op":"stop"}
  ]
}
```

The example supplies just the graphics and controller data. Add the gameplay fields your mod needs. Repeat the input state on each tick where buttons stay down. Read input during tick and store the result for drawing.

| Field | Simulator behaviour |
| --- | --- |
| `width`, `height` of a draw step | Physical output dimensions in pixels. The runtime converts them to a viewport 1080 reference points high, preserving the aspect ratio. A 1280 × 720 draw uses 1920 × 1080 logical points. |
| `snapshot.safeArea` | Rectangle in **logical points**. Intersected with the viewport. Omit for the full viewport. During tick, size queries use the last draw dimensions and return NOT_READY before the first frame. |
| `snapshot.viewProjection` | Optional row-major list of 16 numbers. Multiply by column (x, y, z, 1). Accept positive W and X, Y, Z in [−W, W]. Divide by W and map to display points with Y inverted. Omit for NOT_READY. |
| `snapshot.input.available` | Defaults to true. False simulates loss of the controller, releases focus and resets edge history. A missing input snapshot represents a neutral pad. |
| `snapshot.input.buttons` | Map of physical [PadButton](../../api/types.md) names to booleans. Missing buttons are up. The first snapshot and reconnection suppress already-held buttons until released. |
| `snapshot.input.left`, `right` | Stick vectors with components from −1 to 1. Positive Y points down. The script selects a radial dead zone with Input.stick. |
| `snapshot.input.l2`, `r2` | Normalized trigger travel. Analog values override button flags. Digital state goes down at 0.55 and up at 0.45. |

A delayed tick produces at most one repeat pulse. Multiple readers in a tick see the same transitions. Focus grants arrive through a task on the next tick. The command-line preview runs one package at a time. The runtime test instantiates two mods with a shared focus owner table and checks the conflict, release and disconnect paths. Focus has no effect on physical devices.

## Inspect the display list

Inspect `frames[n].commands` in the JSON trace. Each command captures its arguments by value, including defaults. All handlers of one mod share the draw budget. Each handler starts with clean state. The recorder sorts by ascending layer, then by submission order. A later draw starts an empty list. A shape rejected by validation or a quota consumes no drawing budget.

* `op` names a primitive such as `rect`, `text`, `arc` or `image`. Geometry uses the matching Draw parameter names. `order` is one-based. `layer` runs from −128 through 127.
* `transform` stores a uniform scale, rotation and translation. Local (x, y) maps to (a × x + c × y + tx, b × x + d × y + ty).
* `clip` is the current intersection in viewport coordinates. Clip before rotating content. A new clip under a rotation other than a multiple of 90° returns UNSUPPORTED and leaves the previous clip intact.
* `opacity` multiplies each command's alpha. Colors contain straight RGBA bytes. Gradient direction and arc sweep follow local axes.
* Text includes `style`, `metrics` and laid-out `lines`. Each line's X and Y are offsets from the requested position. The SVG uses these offsets and the measured baseline.

The SVG command reads only the selected frame's drawing fields. It validates operation names, attributes, finite numeric ranges, counts, colors, transforms and asset names. The file limit is 32 MiB. Preview coordinates and lengths are limited to a magnitude of ten million points. Literal text is escaped. The renderer emits only fixed SVG elements with internal clip and gradient references. It never follows a path or URL in the trace.

## Resources and limits

The simulation supports all seven graphics-domain modules. The following limits affect fidelity.

* **Images.** The simulator reads package-local PNG header metadata. It tests asynchronous loading, source dimensions, cropping, ownership and budgets. It does not decode pixels or verify a complete PNG stream. The default SVG shows a crossed, tinted placeholder. Use [render.py with --assets](symbols.md#use-your-own-png) to decode a real image and embed its full pixels, including any areas hidden by the crop.
* **Fonts.** A TTF supplies a handle backed by file metadata. The preview uses the same deterministic metrics for every face. Each cell advances 0.6 × size and the first baseline is 0.8 × size. Common combining marks and joined sequences share a cell. Full font parsing, glyph fallback, bidirectional layout and complex shaping remain unimplemented. The SVG uses an installed system font and the recorded advance.
* **Retention.** Releasing a handle invalidates new calls immediately. An image or face in the previous list still counts until that list is replaced or discarded. Additional asset requests can fail with LIMIT during this interval.
* **Projection and composition.** Camera input comes entirely from the supplied matrix. The preview has no occlusion, game scene or system overlays. A successful SVG verifies the simulated layout, with live rendering still untested.

The [profile](../../spec/profile.json) specifies per-pass and asset budgets. The runtime enforces 512 drawing commands, 4096 geometry points, 4096 glyphs, 64 explicit measurements and 16 saved states. Asset metadata accounts for up to 16 textures, 16 MiB decoded RGBA, four font faces and four simultaneous asset tasks.

## Reproduce the checks

Use local trusted interpreters. The Python renderer tests read synthetic data only.

```sh
python3 tests/test_render.py -v
python3 tools/runtime_tests.py lua graphics --interpreter lua
python3 tools/runtime_tests.py luau graphics --interpreter luau
```

The tests cover independent callbacks, layer ordering, transformed clips, empty replacement frames, rejected shapes, quota boundaries, Unicode labels, repeat timing, focus conflicts, cancellation, stale handles and resource retirement. The SVG checks also exercise missing frames, malformed records and text that resembles markup.
