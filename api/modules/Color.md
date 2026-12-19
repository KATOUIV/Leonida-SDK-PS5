# Color

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Pure helpers for straight-alpha sRGB colors with integer channels in 0..255.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Color.hex

`L.Color.hex(value:string) -> Color`

Parse exactly #RRGGBB or #RRGGBBAA, case insensitive. Omitted alpha is 255.

- Permission `baseline`
- Allowed in start, tick, draw, stop
- Additional errors INVALID_ARGUMENT

### Color.lerp

`L.Color.lerp(a:Color, b:Color, t:number) -> Color`

Interpolate all four byte channels at t in 0..1. Round halves up.

- Permission `baseline`
- Allowed in start, tick, draw, stop
- `t` 0 to 1 inclusive
- Additional errors INVALID_ARGUMENT

### Color.rgba

`L.Color.rgba(r:integer, g:integer, b:integer, a:integer?) -> Color`

Build a color from byte channels. Alpha defaults to 255. Values outside 0..255 fail.

- Permission `baseline`
- Allowed in start, tick, draw, stop
- `r` 0 to 255 inclusive
- `g` 0 to 255 inclusive
- `b` 0 to 255 inclusive
- `a` 0 to 255 inclusive
- Additional errors INVALID_ARGUMENT

### Color.withAlpha

`L.Color.withAlpha(color:Color, alpha:integer) -> Color`

Return a copy with alpha replaced by a byte in 0..255.

- Permission `baseline`
- Allowed in start, tick, draw, stop
- `alpha` 0 to 255 inclusive
- Additional errors INVALID_ARGUMENT
