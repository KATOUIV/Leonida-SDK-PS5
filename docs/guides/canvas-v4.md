# Canvas v4

**Experimental · game verification pending.** Canvas v4 adds five layout helpers and a rectangular drawing clip to [Motion v1](motion.md). The [profile](../../spec/canvas-v4.json) includes 88 operations. Permissions and limits are unchanged. Authors control all positions, styling, navigation and state.

## Recognize legacy calls

This profile offers metadata for 22 symbolic names, including both animation names from Motion v1. Use `Native.describe` to find the corresponding typed operation and `Native.aliases` for the reverse list. The [migration guide](migration.md) explains how to check prerequisite permissions and how to review a script without executing it.

## Build a scrolling panel

Use the reference coordinates returned by `Graphics.safeArea()`. Keep the header outside the scrolling region. Save the drawing state, set a window, move the rows, then restore the original state before drawing the footer. Only draw visible rows and the two boundary rows. This keeps work bounded even with a long history.

```lua
local L = require("@leonida/sdk")
local ink = L.Color.hex("#E0ECFF")
local fill = L.Color.hex("#183450")
local scroll = 8
L.Events.onDraw(function()
    if not L.SDK.has("graphics.draw") then return end
    local area = L.Graphics.safeArea()
    if not area or area.width < 280 or area.height < 156 then return end
    local panel = L.Math.rect(area.x, area.y, 280, 156)
    local window = L.Layout.inset(panel, 12, 12)
    local _, err = L.Draw.push()
    if err then return end
    local _, clipError = L.Draw.clip(window)
    if not clipError then
        L.Draw.translate(L.Math.vec2(window.x, window.y - scroll))
        for i = 0, 4 do
            L.Draw.rect(L.Math.rect(0, i * 32, window.width, 30), fill)
            L.Draw.text("Row " .. (i + 1), L.Math.vec2(8, i * 32 + 5), ink, {size = 16})
        end
    end
    L.Draw.pop()
end)
```

The upper and lower strips lose the part outside the window. Only the three complete labels remain. `Draw.clip` intersects the existing clip with a local rectangle transformed at the time of the call. A later translation or scale leaves the window in place. Nested clips can shrink the window to zero. `Draw.pop` restores the previous window and transform. Each callback begins with the full viewport.

## Geometry and cost

| Operation | Behaviour |
| --- | --- |
| `Layout.inset(rect, h, v?)` | Remove both margins on each axis. A missing vertical margin uses `h`. An overfull axis collapses to its centre. |
| `Layout.point(rect, u, v)` | Convert two fractions from 0 to 1 into a point. Use 0.5 for the centre. |
| `Layout.fit(rect, aspect)` | Centre the largest box with this positive width-to-height ratio. |
| `Layout.contains(rect, point)` | Include the upper and left edges. Exclude the right and lower edges. |
| `Layout.intersect(a, b)` | Return a positive-area overlap or `nil` for touching or separated boxes. |
| `Draw.clip(rect)` | Intersect in screen coordinates. Requires `graphics.draw` and a draw callback. |

Layout is pure geometry and needs no permission. Negative dimensions, invalid fractions, nonpositive aspect ratios and overflowing extents produce `INVALID_ARGUMENT`. Call `Font.measure` for text estimates and leave enough margin for different glyph shapes.

- Square-cornered rectangles, horizontal and vertical line segments, gradient strips and border pieces are cropped individually.
- A rounded rectangle or circle crossing the boundary disappears as a whole. Each line of text must fit by its estimated width and line height. Font measurements are approximate, so this is unsuitable for concealing sensitive content.
- A clip costs no command. A submission counts toward the individual 72-command limit even when fully outside. A failed batch adds nothing. Only surviving commands enter the trace, with consecutive submission numbers. The [compositor](compose.md) counts visible submissions against the shared budget after alpha filtering.

## Check Split Board

[Split Board](../../examples/splitboard/main.lua) records manual laps and scrolls the timing history. [Its fixture](../../fixtures/splitboard.json) supplies controller transitions and timestamps. Start with static checks.

```sh
python3 tools/sdk.py inspect examples/splitboard --profile canvas-v4
python3 tools/sdk.py show --profile canvas-v4 Draw.clip
```

Hold **L1 + R1** for each shortcut. Press **R3** to start a run or finish a lap, **L2** for older results, **R2** for newer results, and click the **touchpad** to reset. The game also receives these buttons. The example retains 32 recent laps and the fastest time of the session. Pausing or losing input suspends timing. Stopping or reloading the mod clears the session.

Frame 1 shows lap 06 with lap 03 fastest. Frame 2 keeps three complete rows between 18-point and 20-point background strips. Frame 6 is empty while input is unavailable. Frame 8 sets a new record. Frame 9 returns to the initial view. A full board submits 35 commands at rest and up to 36 while scrolling. The offline example suite checks every integer offset of the 40-point row with two panels sharing 72 slots.

The simulator has **no sandbox**. Personally review all package sources, imports, [runtime](../../runtime/) and tools first. Use a trusted local Lua 5.4 interpreter. Select `canvas-v4` explicitly to reproduce whole-line visibility. The full simulator uses general SVG clipping.

```sh
python3 tools/simulate.py examples/splitboard --profile canvas-v4 --fixture fixtures/splitboard.json --trusted --interpreter lua5.4 --out laps.json
python3 tools/render.py laps.json --frame 1 --out laps.svg
```
