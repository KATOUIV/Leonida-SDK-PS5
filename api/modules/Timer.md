# Timer

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Timers use active simulation time. Never busy-wait in a callback.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Timer.after

`L.Timer.after(ms:integer, fn:TimerHandler) -> Subscription`

Run once on the first eligible tick after 0 to 86400000 ms. Zero means the next tick.

- Permission `baseline`
- Allowed in start, tick
- `ms` 0 to 86400000 inclusive
- Additional errors none declared

### Timer.every

`L.Timer.every(ms:integer, fn:TimerHandler) -> Subscription`

Repeat every 1 to 86400000 ms. Late intervals run once. Cancel with Events.off.

- Permission `baseline`
- Allowed in start, tick
- `ms` 1 to 86400000 inclusive
- Additional errors none declared

### Timer.now

`L.Timer.now() -> number`

Monotonic session milliseconds at callback entry. Not wall clock time.

- Permission `baseline`
- Allowed in start, tick, draw, stop
- Additional errors none declared
