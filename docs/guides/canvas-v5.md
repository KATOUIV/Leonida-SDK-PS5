# Canvas v5

Use [Canvas v5](../../spec/canvas-v5.json) for custom dials, graphs and filled indicators. This experimental profile extends [Analog v1](analog.md) to 105 operations with the same 17 permissions. Give an assistant the [profile reference](../../llms-canvas-v5.txt). Live verification is pending.

## Draw a dial

Declare `graphics.draw` in the manifest. Use `Draw` in a draw callback. Coordinates use a 1920 × 1080 reference space. Positive X points right and positive Y points down.

```lua
local L = require("@leonida/sdk")
local p, D = L.Math.vec2, L.Draw
local ink = L.Color.hex("#52EED1")
if L.SDK.supports("Draw.arc") and L.SDK.supports("Draw.polygon") then
    L.Events.onDraw(function()
        if not L.SDK.has("graphics.draw") then return end
        D.arc(p(320, 320), 120, 135, 270, ink, 8)
        D.line(p(320, 320), p(400, 240), ink, 3)
        D.polygon({p(410, 230), p(389, 237), p(403, 251)}, ink)
    end)
end
```

This example uses five commands. The author controls the layout and interaction. For a live reading, update local state on tick and draw from that state. Clear stale values when permissions change or a vehicle disappears.

## Geometry and cost

| Operation | Input | Commands |
|---|---|---|
| `Draw.line(a, b, color, width?)` | Two distinct points | 1 |
| `Draw.polyline(points, color, width?, closed?)` | 2–256 points, at least 3 when closed. Omit a repeated closing point when using `closed=true`. | With a diagonal, round the edge count divided by 9 up. Otherwise use one rectangle per edge. |
| `Draw.arc(center, radius, startDegrees, sweepDegrees, color, width?)` | Positive radius. Start at the right for 0°. Positive sweeps turn clockwise. Use −360° to 360°. Thickness cannot exceed the diameter. | Zero sweep costs 0. Otherwise round the absolute sweep divided by 90° up. |
| `Draw.polygon(points, color)` | 3–256 strictly convex vertices in either direction around the boundary. Omit the repeated starting point. | Round the vertex count minus 2 divided by 8 up. |

Width defaults to 1. Horizontal and vertical strokes keep the earlier rectangle rules. Other strokes require a positive width up to 256 after scaling. Transformed path coordinates must stay within ±16,384. Zero-length edges, collinear polygon corners, self-intersections and multiple windings in a polygon yield `INVALID_ARGUMENT`.

Arcs use line segments spanning at most 10° each. A command holds up to ten points. Adjacent stroke batches share one point. Polygon batches share the first vertex and the previous endpoint. Repeated vertices count against the point budget. The SVG preview uses round ends and joins for strokes. Antialiasing and translucent seams between batches can differ across renderers.

A vector call reserves the whole shape before drawing. `LIMIT` leaves the command list unchanged. With an explicit [clip](canvas-v4.md), the whole vector shape disappears if any vertex, including half the stroke width, falls outside the clip. This still spends the local budget. Axis-aligned rectangles retain their existing crop behavior. Use `Graphics.usage()` during drawing and [compose](compose.md) to check the shared 72-command limit across panels.

## Verify Gauge

[Gauge](../../examples/gauge/main.luau) also needs `player.read` and `vehicle.read`. Start with static inspection. Only run the remaining commands after reviewing the package and runtime and selecting a trusted Luau interpreter. Simulation runs with your system privileges and has no sandbox.

```sh
python3 tools/sdk.py inspect examples/gauge --profile canvas-v5
python3 tools/simulate.py examples/gauge --profile canvas-v5 --trusted --interpreter luau --fixture fixtures/gauge.json --out gauge.json
python3 tools/render.py gauge.json --frame 2 --out gauge.svg
python3 tools/compose.py --panel Gauge.luau gauge.json all --out timeline.svg --strict
```

The [fixture](../../fixtures/gauge.json) starts at rest. Frame 2 shows 180 km/h in 30 commands. At 288 km/h the digital display keeps the reading while the pointer stops at 240 and the arc turns amber. Frames 4, 6 and 8 should be empty. See the [geometry checks](../../tests/runtime/paths.lua) for winding, clipping and budget failures.
