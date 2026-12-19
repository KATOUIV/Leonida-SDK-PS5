# Drawing an interface in story mode

**Public beta 0.1.0 · PS5 story mode.** The full drawing design covers Lua and Luau. For export, apply the narrower limits of your [target profile](../../api/compatibility.md). The [declarations](../../spec/modules/graphics.json) define the signatures, allowed phases and errors. A host may support a subset. Check `L.SDK.supports("Draw.gradient")` separately from `L.SDK.has("graphics.draw")`.

The mod owns the appearance, layout, navigation and state of its interface. Read the controller in `onTick`, then paint the latest state in `onDraw`. The two callbacks may run at different rates. A new frame can reuse old simulation data. A display refresh can replay the previous completed list without calling the script.

| Manifest permission | Purpose |
| --- | --- |
| `graphics.draw` | Read the viewport, measure text and record shapes, text and images. |
| `graphics.assets` | Load images and fonts bundled by the author. A built-in font is available with drawing alone. |
| `input.read` | Read controller snapshots, transition events and display labels. |
| `input.focus` | Ask for exclusive routing among SDK mods. Also request `input.read` to use it. |

Color and layout calculations are pure and need no permissions. The three complete examples are independent entry files. They use no game-owned artwork.

## A small readout

Request `graphics.draw` and `input.read`. This example visualizes the right trigger. Even when the controller goes away, the readout stays within the safe area and displays a neutral value.

```lua
local L = require("@leonida/sdk")
local bg = L.Color.rgba(12, 21, 33, 224)
local ink = L.Color.rgba(244, 249, 253)
local accent = L.Color.hex("#53DEB3")
local pressure = 0

L.Events.onTick(function()
    pressure = L.Input.trigger("r2") or 0
end)

L.Events.onDraw(function()
    local safe = L.Graphics.safeArea()
    if not safe or safe.width < 260 or safe.height < 80 then return end
    local x, y = safe.x + safe.width - 260, safe.y
    local label = string.format("R2  %d%%", math.floor(pressure * 100 + 0.5))
    L.Draw.rect(L.Math.rect(x, y, 260, 80), bg, 10)
    L.Draw.text(label, L.Math.vec2(x + 16, y + 10), ink, {size = 26})
    L.Draw.rect(L.Math.rect(x + 16, y + 56, 228 * pressure, 8), accent)
end)
```

## Coordinates and projection

A point is one logical unit. The display has height 1080 and width `floor(1080 * aspect + 0.5)`, where aspect is the visible display width divided by its height. At 16:9 this gives 1920 × 1080 on both 1080p and 2160p outputs. Use the actual frame dimensions. The origin is at the top left. X increases rightward and Y downward. A rectangle covers `[x, x + width)` and `[y, y + height)`. Right and bottom anchors are useful for alignment even though the edge itself is excluded.

* `Graphics.viewport()` covers the full logical display. The default clip is this rectangle. `Graphics.safeArea()` returns the recommended subrectangle for important content. It does not impose a clip. Recompute positions when the viewport or safe area changes.
* `Layout.point(box, 0.5, 0.5)` returns the center. `Layout.inset(box, 12)` removes 12 points on each edge. `Layout.fit(box, width / height)` preserves the aspect of an image. An empty box fits a zero-size rectangle at its center.
* `Graphics.project(worldPoint)` uses the camera snapshot for this draw, before local transforms. A visible point returns viewport coordinates. A point behind the camera or outside the view returns nil without error. The host can report `NOT_READY` for a missing camera snapshot or `UNSUPPORTED` for unavailable projection. A successful projection says nothing about walls between the camera and the point.

## Recording and composition

Each draw pass starts with an empty list per mod. Each callback begins at layer 0 with identity transform, full viewport clip, opacity 1 and an empty stack. A call records a copy of its arguments and state. Later changes to a Lua table cannot change the drawing. Callbacks run in registration order. A successful empty pass clears the previous frame. On stop, reload or exit from story mode the host removes the list and its retained assets.

Within a mod, lower integer layers appear underneath higher layers. Equal layers keep submission order across callbacks. Layers run from −128 through 127. They cannot change placement relative to other mods. The host composes complete mod lists in stable activation order, newest on top. System prompts retain priority.

`push()` saves transform, clip, opacity and layer. `pop()` restores them together. Returning from a callback discards unpopped state. Always pair successful pushes with pops, including on early exits. An empty pop reports `INVALID_ARGUMENT`. The seventeenth push reports `LIMIT`. In either case the current state is unchanged.

Transform calls append operations in local coordinates. With column vectors, each update is `M = M * operation`. Translating by (100, 40) and then rotating 90° maps local (10, 0) to (100, 50). Positive angles run clockwise. Rotation and uniform scale accept optional local pivots. A pivot remains fixed by that operation. Scale affects strokes, radii and text. The total scale must stay between 1/64 and 64 inclusive.

[Canvas v4](../guides/canvas-v4.md) crops rectangular pieces before submission. A partially visible text line, circle or rounded box is omitted. Individual command quotas include discarded pieces. The shared display list only receives the surviving primitives.

`clip(rect)` intersects the current clip with the four corners of the transformed rectangle at the time of the call. Subsequent transforms leave that region fixed. An empty intersection hides all following draws until restored. A host unable to clip an arbitrarily rotated rectangle must return `UNSUPPORTED` and preserve the previous clip. Skip the affected content on failure.

```lua
-- Helper called from onDraw with L in scope
local function drawWindow(bounds, offset, paint)
    local _, err = L.Draw.push()
    if err then return end
    local _, clipError = L.Draw.clip(bounds)
    if not clipError then
        L.Draw.translate(L.Math.vec2(bounds.x, bounds.y - offset))
        paint()
    end
    L.Draw.pop()
end
```

### Shapes and colors

Coordinates, widths and angles must be finite. Negative rectangle dimensions fail. A zero-area fill or destination image, zero-length line, or zero sweep draws nothing. An empty clip still consumes the normal drawing budget. A border runs inside its rectangle. Its inner radius is the outer radius minus width, floored at zero. Lines and arcs have flat ends. Arc radius is measured at the middle of the stroke. Positive sweeps follow the same direction as rotation. A full turn produces a closed ring. A polygon may wind in either direction and must have no crossing edges, repeated corners or collinear adjacent edges.

Color channels are straight sRGB bytes. The last byte is alpha, with 0 transparent and 255 opaque. Hex accepts exactly `#RRGGBB` or `#RRGGBBAA`. Numeric channels outside 0..255 and nonintegers fail. Interpolation blends each byte separately and rounds halves up. Gradients use this same interpolation between opposite edges. Image tint multiplies corresponding channels, divided by 255. State opacity multiplies the resulting alpha. Composite source over destination using normalized sRGB components and alpha. With premultiplied components, the formula is `out = source + destination * (1 - sourceAlpha)` for color and alpha. Authors supply straight colors throughout.

### Frame budgets

These are shared by all callbacks of one mod in the same pass. `Graphics.usage()` reports amounts used so far. Calling it costs no drawing commands.

| Budget | Limit | Accounting |
| --- | ---: | --- |
| Draw commands | 512 | One per accepted shape, text or image call including transparent and empty draws. State changes cost zero commands. |
| Text glyphs | 4096 | Sum of the glyph counts reported by the corresponding text layouts. |
| Geometry points | 4096 | Two per line, one per supplied polyline or polygon vertex, four per rectangle, outline, gradient or image, one per circle or arc. Text uses only the glyph budget. |
| Measurements | 64 | Explicit Font.measure calls per tick or per draw pass, with separate counters. |
| Saved states | 16 | Per callback. Popping frees a slot immediately. |

A refused command returns `nil, err` without recording anything or charging its counters. Previous commands remain intact. Draw essential information before optional details, then use layers for visual ordering. Stop adding optional content after a `LIMIT` error.

## Text and fonts

`Draw.text` and `Font.measure` share a layout. Input is literal UTF-8, up to 2048 bytes. LF starts a new line. CRLF counts as one LF. Reject malformed UTF-8, lone CR and other control characters, including tabs and NUL, with `INVALID_ARGUMENT`. Strings have no markup or control substitution. The default face covers printable ASCII. Use a licensed package font for additional characters. Missing glyphs use the built-in fallback, then a replacement mark. A missing glyph cannot change the measured width between layout and drawing.

| TextStyle field | Default | Proposed rule |
| --- | --- | --- |
| `font` | Built-in | A live font owned by this mod. |
| `size` | 24 | 4..256 local points per em. |
| `align` | `left` | `left`, `center` or `right` places that edge or center of each retained line at position.x. |
| `lineHeight` | 1.25 × size | From size to 4 × size in points. |
| `maxWidth` | Unbounded | Positive local points, measured before transformations. |
| `overflow` | `clip` | `clip`, `ellipsis` or `wrap`. Without maxWidth only explicit breaks apply. |
| `maxLines` | 32 | Integer 1..32. Omit further lines and set truncated. |

The supplied Y position is the top of the first line box. The first baseline is at Y plus `metrics.baseline`. Width is the largest retained line advance within the width limit. Height is line count times line height. Whitespace advances count toward width. An empty string has zero lines, glyphs, width, height and baseline. Explicit empty lines in a nonempty string consume line height. Line breaks cost no glyphs.

Apply font fallback and shaping before measuring a line. Wrap at the last fitting whitespace boundary, dropping the separating whitespace at that break. With no break opportunity, split at a grapheme boundary. A single oversized cluster gets a line of its own and is clipped. Ellipsis removes trailing clusters until a single ellipsis fits, using three periods if necessary. If even the marker cannot fit, that line is blank. Ellipsis also marks omitted lines on the last retained line. Clip mode crops at the horizontal limit. Only omitted or cropped content sets `truncated`. The glyph charge includes retained glyphs and an inserted marker before the outer draw clip. Layout and drawing must agree on line breaks, fallback and advances. The SDK does not guarantee full bidirectional layout, complex-script shaping or color emoji across hosts.

## Loading an image or typeface

Request `graphics.assets` for loading and `graphics.draw` to display the result. Name a package-relative path exactly, including the `assets/` prefix. The package rules apply to nested paths. No manifest asset list is required. Absolute paths, links, parent traversal, other packages and URLs are forbidden. Only include assets you may redistribute.

| Kind | Accepted file | Live budget per mod |
| --- | --- | --- |
| Texture | Static non-interlaced 8-bit RGB or RGBA PNG, 1..2048 pixels per axis, up to 8 MiB per file | 16 textures and 16 MiB decoded in total, counted as width × height × 4 bytes. |
| Font | A single static TrueType face in a .ttf file up to 2 MiB | 4 loaded faces. The built-in face is exempt. |

The combined package asset limit is 32 MiB on disk. Four asset tasks may run at once across both loaders, within the SDK limit of 32 active tasks per mod. Each successful load owns a separate handle and counts against its budget, even for the same path. Cache and reuse it. Check dimensions and decoded size before allocating. Corrupt or unsupported formats fail with `UNSUPPORTED`. Bad paths fail with `INVALID_ARGUMENT`, missing files with `NOT_FOUND`, read failures with `IO`, and exceeded budgets with `LIMIT`.

Start the task once, poll in tick and consume its terminal result once. Avoid loading in a draw callback. The following example assumes the author has supplied an original `assets/marker.png`. It keeps drawing a plain dot if loading fails.

```lua
local L = require("@leonida/sdk")
local pending, marker
local white = L.Color.rgba(255, 255, 255)

L.Events.onStart(function()
    pending = L.Texture.load("assets/marker.png")
end)

L.Events.onTick(function()
    if pending and L.Task.status(pending) ~= "pending" then
        local image, err = L.Task.result(pending)
        pending = nil
        if err then L.Debug.warn(err.code) else marker = image end
    end
end)

L.Events.onDraw(function()
    local area = L.Graphics.safeArea()
    if not area then return end
    local center = L.Layout.point(area, 0.5, 0.5)
    if marker then
        L.Draw.image(marker, L.Math.rect(center.x - 16, center.y - 16, 32, 32))
    else
        L.Draw.circle(center, 4, white)
    end
end)

L.Events.onStop(function()
    if pending then L.Task.cancel(pending) end
    if marker then L.Texture.release(marker) end
end)
```

An optional image source rectangle uses pixel boundaries within the original texture. Its coordinates and dimensions must be whole numbers, with positive width and height. Out-of-range crops fail. The target rectangle uses logical points. For a sprite sheet, use a different source rectangle with the same handle. To use a custom typeface, substitute `Font.load`, put the resulting handle into `TextStyle.font`, then call `Font.release` when done.

Release prevents future use immediately. Already completed drawing lists retain the resources they reference until replaced or removed. Retained resources still count toward the budget. A second release or a later draw with an expired handle fails with `STALE_HANDLE`. Another mod's handle fails with `NOT_OWNED`. The host must clean up all resources on stop or reload, including unread successful task results.

## Controller and focus

Only the local story controller is in scope. Use physical button names from `PadButton`. The touchpad offers a click only. `Input.label` returns a short display string. It cannot reveal current button state. Button transitions, duration, sticks and triggers are tick-only. All reads of the same snapshot agree across callbacks, with no consumption on read.

* `pressed` fires on the first observed down tick. `held` includes that tick. `released` fires on the next observed up transition. `heldMs` is the floor of elapsed monotonic tick milliseconds since press, or zero when up.
* `repeatPressed` fires on press and when elapsed hold time crosses delay + N × interval for N ≥ 0. Default delay is 350 ms and interval is 90 ms. Compare with the previous snapshot, independent of how often the function was called. Missed intervals coalesce into one pulse.
* For a stick vector of magnitude m and dead zone d, return zero when m ≤ d. Otherwise preserve direction and use magnitude `(min(m, 1) - d) / (1 - d)`. The default d is 0.15. Right and down are positive. Trigger travel is 0..1. Digital triggers go down at 0.55 and back up at 0.45.
* During disconnect, host capture or another mod's focus, `available()` is false. Button queries return false, timers and triggers return zero and sticks return (0, 0). No synthetic releases occur. On first availability or recovery, suppress already-down buttons until they return to neutral. Analog readings resume immediately. Never replay missed edges.

Focus is optional. When nobody has it, all eligible mods see the same inputs. `Input.focus()` requires both input permissions and returns a task. By default it does not block gameplay. With the optional [menu controls extension](../guides/controls.md#menu-controls), a visible panel may reserve the D-pad, Cross and Circle. The host retains its own controls and system shortcuts. No controller combination is guaranteed conflict-free. Prefer an explicit user choice before enabling an interactive view.

A grant becomes effective at a tick boundary. The first eligible request in host dispatch order wins. A competing or duplicate request fails with `CONFLICT` and is never queued for a later surprise grant. Unavailable input yields `NOT_READY`. Only one SDK focus lease exists at a time, and it counts toward the owner's 64-lease limit. The current snapshot stays immutable. Release when the view closes. At the next routing boundary, normal shared input resumes with the neutral-button rule above. Disconnect, host takeover, session exit, unload and fault revoke focus. Check `Input.focused()` before handling a modal interaction.

```lua
-- Request graphics.draw, input.read and input.focus. Hold L1 and press Square.
local L = require("@leonida/sdk")
local pending, lease
local selected = 1
local swatches = {
    L.Color.hex("#F3AC52"),
    L.Color.hex("#53DEB3"),
    L.Color.hex("#AD96FF")
}
local ink = L.Color.rgba(255, 255, 255)
local bg = L.Color.rgba(18, 19, 26, 235)

L.Events.onTick(function()
    if pending then
        if L.Task.status(pending) == "pending" then return end
        lease = L.Task.result(pending)
        pending = nil
        return
    end
    if lease then
        if not L.Input.focused() or L.Input.pressed("circle") then
            L.Lease.release(lease)
            lease = nil
        elseif L.Input.repeatPressed("dpadRight") then
            selected = selected % 3 + 1
        end
    elseif L.Input.held("l1") and L.Input.pressed("square") then
        pending = L.Input.focus()
    end
end)

L.Events.onDraw(function()
    if not lease or not L.Lease.active(lease) then return end
    local area = L.Graphics.safeArea()
    if not area or area.width < 420 or area.height < 84 then return end
    local x, y = area.x, area.y
    L.Draw.rect(L.Math.rect(x, y, 420, 84), bg, 8)
    L.Draw.circle(L.Math.vec2(x + 42, y + 42), 24, swatches[selected])
    local hint = "Right to cycle, Circle to close"
    L.Draw.text(hint, L.Math.vec2(x + 84, y + 28), ink, {size = 20, maxWidth = 320})
end)

L.Events.onStop(function()
    if pending then L.Task.cancel(pending) end
    if lease then L.Lease.release(lease) end
end)
```

The preview changes only a local color selection. Circle dismisses it. The host can revoke a lease before its task result is consumed. Check current focus on the next tick, as shown above.

## Suggested conformance checks

These are suggested host tests. Record results for each build separately.

| Scenario | Expected observation |
| --- | --- |
| Render the readout on 1920 × 1080 and 3840 × 2160 outputs. Change safe insets during replay. | Both use the same logical width. The next completed pass follows the new safe right edge. |
| Submit text first on layer 2, then a filled rectangle on layer 1. Change layers in another callback. | The text stays above the background. The second callback starts on layer 0. |
| Clip a 100 × 40 window, translate its contents, then pop. | Scrolled content stays within the original window. The next sibling draws unclipped. |
| Fill the state stack, try one more push, then pop 16 times. Submit 513 circles. | Extra push and final circle report LIMIT. All prior accepted state and draws remain valid. |
| Measure and draw a mixed-accent label with maxWidth and ellipsis. Try malformed UTF-8. | Same advances, truncation and glyph count in both paths. Invalid input records nothing. |
| Load one 2048 × 2048 opaque image and request another pixel of decoded storage. Release the first after drawing. | The second cannot fit. Replay remains valid. The budget becomes available after replacement of the old list. |
| Read the same press in two callbacks, skip several repeat periods and disconnect while held. | Reads agree. One repeat pulse occurs. No false release or reconnect press occurs. |
| Request focus simultaneously in two mods, then unload the winner while a button is held. | One grant and one CONFLICT. Shared input returns without an accidental press. |
| Call Draw.text from tick or Input.pressed from draw. | WRONG_PHASE, no side effects. A missing permission yields DENIED for an otherwise valid call. |

The proposal provides a 2D drawing surface and a controller snapshot. It has no ready-made widgets, UI navigation model, game interface replacement, arbitrary asset lookup, video playback, pixel readback, runtime shaders or controller injection. Rendering quality, exact glyph coverage and throughput require validation on an implementing host.
