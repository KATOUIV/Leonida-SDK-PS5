# Font

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Typeface ownership and text layout. The built-in face needs no asset permission.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Font.load

`L.Font.load(path:string) -> Task<FontRef>`

Load a static TrueType face from assets/ with a .ttf suffix. Up to 4 faces, each at most 2 MiB.

- Permission `graphics.assets`
- Allowed in start, tick
- Additional errors INVALID_ARGUMENT, NOT_FOUND, UNSUPPORTED, LIMIT, IO, CANCELLED

### Font.measure

`L.Font.measure(text:string, style:TextStyle?) -> TextMetrics`

Measure literal UTF-8 with the same line breaking and fallback as Draw.text, before transforms and clipping. Up to 2048 bytes per call and 64 calls per tick or draw pass.

- Permission `graphics.draw`
- Allowed in tick, draw
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, LIMIT, UNSUPPORTED

### Font.release

`L.Font.release(font:FontRef) -> void`

Invalidate an owned face for future requests. Recorded text keeps its original metrics and glyphs.

- Permission `graphics.assets`
- Allowed in start, tick, stop
- Additional errors STALE_HANDLE, NOT_OWNED
