# Layout

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Pure 2D geometry in points. Rectangles have nonnegative extents and exclude their right and bottom edges.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Layout.contains

`L.Layout.contains(bounds:Rect, point:Vec2) -> boolean`

Test a point against the half-open rectangle. Empty rectangles never contain a point.

- Permission `baseline`
- Allowed in start, tick, draw, stop
- Additional errors INVALID_ARGUMENT

### Layout.fit

`L.Layout.fit(bounds:Rect, aspect:number) -> Rect`

Centre the largest rectangle with the given positive width-to-height ratio inside bounds.

- Permission `baseline`
- Allowed in start, tick, draw, stop
- Additional errors INVALID_ARGUMENT

### Layout.inset

`L.Layout.inset(bounds:Rect, horizontal:number, vertical:number?) -> Rect`

Inset each pair of sides by nonnegative points. Vertical defaults to horizontal. An overfull axis collapses at its centre.

- Permission `baseline`
- Allowed in start, tick, draw, stop
- Additional errors INVALID_ARGUMENT

### Layout.intersect

`L.Layout.intersect(a:Rect, b:Rect) -> Rect?`

Return the positive-area overlap or nil when the rectangles only touch or are disjoint.

- Permission `baseline`
- Allowed in start, tick, draw, stop
- Additional errors INVALID_ARGUMENT

### Layout.point

`L.Layout.point(bounds:Rect, u:number, v:number) -> Vec2`

Map two fractions in 0..1 to a rectangle. Half on each axis gives its centre.

- Permission `baseline`
- Allowed in start, tick, draw, stop
- Additional errors INVALID_ARGUMENT
