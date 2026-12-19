# Debug

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Bounded local diagnostics labelled with the mod ID and phase. Never include personal data.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Debug.log

`L.Debug.log(message:string) -> void`

Append a UTF-8 message up to 512 bytes. At most ten accepted messages per second across levels.

- Permission `baseline`
- Allowed in start, tick, draw, stop
- Additional errors none declared

### Debug.warn

`L.Debug.warn(message:string) -> void`

Record a recoverable warning in the same budget.

- Permission `baseline`
- Allowed in start, tick, draw, stop
- Additional errors none declared
