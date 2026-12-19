# Draw

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Immediate 2D commands for a single draw callback. Each callback begins with clean state. Coordinates and lengths use logical points.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Draw.arc

`L.Draw.arc(center:Vec2, radius:number, startDegrees:number, sweepDegrees:number, color:Color, width:number?) -> void`

Stroke a circular arc from the positive X axis. Positive sweep is clockwise. Use a sweep of up to 360 degrees in either direction and a positive width up to twice the radius, default 1.

- Permission `graphics.draw`
- Allowed in draw
- Additional errors INVALID_ARGUMENT, LIMIT

### Draw.blip

`L.Draw.blip(sprite:string, center:Vec2, size:number) -> void`

Draw a static HUD symbol at center. Use blip.0001 through blip.1609. Dynamic and unknown entries return UNSUPPORTED. Size must be 8 to 256 points both before and after scaling. Costs one command and four geometry points. No rotation or partial clipping. Desktop previews substitute labels.

- Permission `graphics.draw`
- Allowed in draw
- `size` 8 to 256 inclusive
- Additional errors INVALID_ARGUMENT, UNSUPPORTED, LIMIT

### Draw.button

`L.Draw.button(button:PadButton, center:Vec2, size:number) -> void`

Draw a controller glyph at center. Size must be 8 to 256 points both before and after scaling. Costs one command and four geometry points. No rotation or partial clipping. Desktop previews use vector controller icons.

- Permission `graphics.draw`
- Allowed in draw
- `size` 8 to 256 inclusive
- Additional errors INVALID_ARGUMENT, UNSUPPORTED, LIMIT

### Draw.circle

`L.Draw.circle(center:Vec2, radius:number, color:Color) -> void`

Fill a circle with a positive radius.

- Permission `graphics.draw`
- Allowed in draw
- Additional errors INVALID_ARGUMENT, LIMIT

### Draw.clip

`L.Draw.clip(bounds:Rect) -> void`

Intersect the current clip with the transformed local rectangle. Later transforms do not move this clip. Restore with pop.

- Permission `graphics.draw`
- Allowed in draw
- Additional errors INVALID_ARGUMENT, UNSUPPORTED

### Draw.gradient

`L.Draw.gradient(rect:Rect, first:Color, last:Color, axis:GradientAxis?) -> void`

Fill a rectangle with two interpolated colors. Default direction is vertical.

- Permission `graphics.draw`
- Allowed in draw
- Additional errors INVALID_ARGUMENT, LIMIT, UNSUPPORTED

### Draw.image

`L.Draw.image(texture:TextureRef, bounds:Rect, tint:Color?, source:Rect?) -> void`

Stretch a loaded image into bounds. Default tint is opaque white. Source defaults to the whole image and uses integer pixel edges.

- Permission `graphics.draw`
- Allowed in draw
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, LIMIT

### Draw.layer

`L.Draw.layer(index:integer) -> void`

Set the local layer for subsequent commands in -128..127. Lower layers draw first. Default 0.

- Permission `graphics.draw`
- Allowed in draw
- `index` -128 to 127 inclusive
- Additional errors INVALID_ARGUMENT

### Draw.line

`L.Draw.line(a:Vec2, b:Vec2, color:Color, width:number?) -> void`

Draw a segment with flat ends. Width is positive, default 1 point.

- Permission `graphics.draw`
- Allowed in draw
- Additional errors INVALID_ARGUMENT, LIMIT

### Draw.opacity

`L.Draw.opacity(value:number) -> void`

Replace the current alpha multiplier with a value in 0..1. Default 1.

- Permission `graphics.draw`
- Allowed in draw
- `value` 0 to 1 inclusive
- Additional errors INVALID_ARGUMENT

### Draw.outline

`L.Draw.outline(rect:Rect, color:Color, width:number?, radius:number?) -> void`

Draw an inside border. Width defaults to 1 point, radius to 0. Both are bounded by half the shorter side.

- Permission `graphics.draw`
- Allowed in draw
- Additional errors INVALID_ARGUMENT, LIMIT

### Draw.polygon

`L.Draw.polygon(points:Vec2[], color:Color) -> void`

Fill a simple strictly convex polygon of 3..256 distinct vertices in boundary order. The closing edge is implicit.

- Permission `graphics.draw`
- Allowed in draw
- Additional errors INVALID_ARGUMENT, LIMIT

### Draw.polyline

`L.Draw.polyline(points:Vec2[], color:Color, width:number?, closed:boolean?) -> void`

Join 2..256 points with bevel joins. Width defaults to 1 point. Closing requires 3 points and defaults to false.

- Permission `graphics.draw`
- Allowed in draw
- Additional errors INVALID_ARGUMENT, LIMIT

### Draw.pop

`L.Draw.pop() -> void`

Restore the last saved state. An empty stack fails without changing state.

- Permission `graphics.draw`
- Allowed in draw
- Additional errors INVALID_ARGUMENT

### Draw.push

`L.Draw.push() -> void`

Save transform, clip, opacity and layer. Up to 16 saved states per callback.

- Permission `graphics.draw`
- Allowed in draw
- Additional errors LIMIT

### Draw.rect

`L.Draw.rect(rect:Rect, color:Color, radius:number?) -> void`

Fill a rectangle with optional rounded corners. Radius defaults to 0 and cannot exceed half the shorter side.

- Permission `graphics.draw`
- Allowed in draw
- Additional errors INVALID_ARGUMENT, LIMIT

### Draw.rotate

`L.Draw.rotate(degrees:number, pivot:Vec2?) -> void`

Append a clockwise rotation in degrees about a local point. Pivot defaults to the local origin.

- Permission `graphics.draw`
- Allowed in draw
- Additional errors INVALID_ARGUMENT

### Draw.scale

`L.Draw.scale(factor:number, pivot:Vec2?) -> void`

Append a uniform scale about a local point, default origin. The cumulative scale must stay in 1/64..64.

- Permission `graphics.draw`
- Allowed in draw
- Additional errors INVALID_ARGUMENT

### Draw.text

`L.Draw.text(text:string, position:Vec2, color:Color, style:TextStyle?) -> void`

Draw literal UTF-8 at an aligned top anchor using Font.measure layout. Up to 2048 bytes per call.

- Permission `graphics.draw`
- Allowed in draw
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, LIMIT, UNSUPPORTED

### Draw.translate

`L.Draw.translate(offset:Vec2) -> void`

Append a translation in local points to the current transform.

- Permission `graphics.draw`
- Allowed in draw
- Additional errors INVALID_ARGUMENT
