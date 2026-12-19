# Events

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Ordered registrations. Handlers never yield and do not run concurrently in a VM.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Events.off

`L.Events.off(subscription:Subscription) -> boolean`

Cancel an owned registration. Returns false if already removed. An executing callback finishes once.

- Permission `baseline`
- Allowed in start, tick, stop
- Additional errors NOT_OWNED, STALE_HANDLE

### Events.onDraw

`L.Events.onDraw(fn:DrawHandler) -> Subscription`

Register a frame callback. Drawing commands still require graphics.draw.

- Permission `baseline`
- Allowed in start
- Additional errors none declared

### Events.onStart

`L.Events.onStart(fn:StartHandler) -> Subscription`

Register during entry evaluation only. Starts in registration order after the entry returns.

- Permission `baseline`
- Allowed in start
- Additional errors CONFLICT

### Events.onStop

`L.Events.onStop(fn:StopHandler) -> Subscription`

Register bounded cleanup in reverse registration order. Never rely on delivery after a fault.

- Permission `baseline`
- Allowed in start
- Additional errors none declared

### Events.onTick

`L.Events.onTick(fn:TickHandler) -> Subscription`

Register a simulation callback. Read input edges here.

- Permission `baseline`
- Allowed in start
- Additional errors none declared
