# Graphics

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Read the latest logical display snapshot. The reference height is 1080 points.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Graphics.project

`L.Graphics.project(position:Vec3) -> Vec2?`

Project a world position in metres using this frame's camera. Return nil for points outside the view. No occlusion test.

- Permission `graphics.draw`
- Allowed in draw
- Additional errors INVALID_ARGUMENT, NOT_READY, UNSUPPORTED

### Graphics.safeArea

`L.Graphics.safeArea() -> Rect`

Return the recommended visible content rectangle in display points, or the full viewport if insets are unavailable.

- Permission `graphics.draw`
- Allowed in tick, draw
- Additional errors NOT_READY

### Graphics.usage

`L.Graphics.usage() -> DrawUsage`

Inspect used commands, glyphs, geometry points and measurements plus stack depth. Proposed limits are 512, 4096, 4096, 64 and 16.

- Permission `graphics.draw`
- Allowed in draw
- Additional errors none declared

### Graphics.viewport

`L.Graphics.viewport() -> Rect`

Return the full logical display with origin at the top left. In draw, dimensions match Frame.width and Frame.height.

- Permission `graphics.draw`
- Allowed in tick, draw
- Additional errors NOT_READY
