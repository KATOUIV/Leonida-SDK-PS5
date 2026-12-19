# Canvas v6

[Canvas v6](../../spec/canvas-v6.json) adds `Draw.rotate` to [Rider v1](rider.md). The experimental profile has 109 operations and 17 permissions. The [AI reference](../../llms-canvas-v6.txt) lists the available calls. Live verification is pending.

## Turn a needle around its base

Declare `graphics.draw`. In `onDraw`, measure the safe area and save the drawing state before turning. Angles are in degrees. Positive angles turn clockwise in screen space. The pivot uses local coordinates and defaults to the local origin. This needle starts upright and turns 45° towards the upper right.

```lua
local L = require("@leonida/sdk")
local D, point = L.Draw, L.Math.vec2
if not L.SDK.supports("Draw.rotate") then return end
local ink = L.Color.hex("#66F4D6")

L.Events.onDraw(function()
    if not L.SDK.has("graphics.draw") then return end
    local area, err = L.Graphics.safeArea()
    if err or not area or area.width < 200 or area.height < 200 then return end
    local x, y = area.x + 100, area.y + 100
    local _, pushError = D.push()
    if pushError then return end
    local _, turnError = D.rotate(45, point(x, y))
    if not turnError then
        D.polygon({point(x, y - 85), point(x + 12, y), point(x - 12, y)}, ink)
    end
    D.pop()
end)
```

Pair each successful `push` with a `pop` even if the rotation or drawing fails. You can save up to 16 states. Translations after a turn follow the rotated axes. Scale is uniform and its cumulative value must stay between 1/64 and 64.

## Keep the panel readable

- Call `Draw.clip` before an arbitrary turn. The clip stays fixed on screen. Changing it while turned requires a multiple of 90°. Other angles return `UNSUPPORTED`.
- Restore an unrotated state before `Draw.text`. A rotated text call returns `UNSUPPORTED` without using a command. `Font.measure` reports local dimensions.
- A rotated vector that extends beyond an explicit clip, including half the stroke width, is omitted as a whole. It still counts against the drawing budget. Keep the entire sweep inside the panel.
- Keep transformed vector coordinates within ±16,384. A scaled stroke must be positive and at most 256 units wide. A malformed pivot or non-finite angle fails with `INVALID_ARGUMENT`.

## Count the commands

Rotation itself uses no drawing commands. The shared HUD fits 72 commands per frame. A shape spanning several commands checks its full cost first. See [Canvas v5](canvas-v5.md) for path geometry and the rules at zero rotation.

| Shape during rotation | Commands |
|---|---|
| Line, polyline or arc | Up to nine edges per command. A zero sweep draws nothing. |
| Convex polygon | Up to eight triangles per command. |
| Rectangle | One polygon for a sharp rectangle. Rounded corners use four segments each and up to three commands. A zero dimension draws nothing. |
| Circle | One command. The center follows the transform. |
| Sharp outline | Four strips, or two when the top and bottom meet. Rounded outlines are unsupported. |
| Gradient | Eight strips. |

## Check Compass

[Compass](../../examples/compass/main.lua) shows the direction of the left stick in screen space. It reads `input.read` on tick and uses `graphics.draw` for the panel. Only the caption snaps to eight directions. The needle tracks the measured angle continuously. With the stick centered, the panel uses 36 commands. Movement takes 43, leaving 29 for other panels.

```sh
python3 tools/sdk.py inspect examples/compass --profile canvas-v6
python3 tools/typecheck.py examples/compass --profile canvas-v6 --luac luac5.4
```

Review the package, its dependencies and the runtime first. Use a trusted local interpreter. The simulator runs with your account privileges and has no sandbox. After review, replay the [17 frames](../../fixtures/compass.json) and render frame 2.

```sh
python3 tools/simulate.py examples/compass --profile canvas-v6 --trusted --interpreter lua5.4 --fixture fixtures/compass.json --out compass.json
python3 tools/render.py compass.json --frame 2 --out compass.svg
```

Expect `UP RIGHT` and `80%`. Compare the labels with the centered frame 0. The dial remains fixed while the colored needle and the short arc move together.
