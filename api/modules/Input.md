# Input

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Controller snapshots sampled once per story tick. Focus is exclusive only among SDK mods. Optional menu capture never claims system controls.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Input.available

`L.Input.available() -> boolean`

Return whether this mod can read the local controller during this tick.

- Permission `input.read`
- Allowed in tick
- Additional errors none declared

### Input.focus

`L.Input.focus(options:FocusOptions?) -> Task<Lease>`

Request exclusive SDK routing for subsequent ticks. Requires input.read as well. Use {capture=true,sounds=true} for optional menu controls. Release the granted lease promptly when interaction ends.

- Permission `input.focus, input.read`
- Allowed in tick
- Additional errors DENIED, NOT_READY, CONFLICT, LIMIT, CANCELLED

### Input.focused

`L.Input.focused() -> boolean`

Return true while this mod owns the active controller focus lease.

- Permission `input.focus`
- Allowed in tick
- Additional errors none declared

### Input.held

`L.Input.held(button:PadButton) -> boolean`

Read the routed down state, including the first pressed tick.

- Permission `input.read`
- Allowed in tick
- Additional errors INVALID_ARGUMENT

### Input.heldMs

`L.Input.heldMs(button:PadButton) -> integer`

Read elapsed whole milliseconds since the observed press. Zero on the first tick or when up.

- Permission `input.read`
- Allowed in tick
- Additional errors INVALID_ARGUMENT

### Input.label

`L.Input.label(button:PadButton) -> string`

Get a short display label for a physical button, suitable for Draw.text. This reads no controller state.

- Permission `input.read`
- Allowed in start, tick, draw
- Additional errors INVALID_ARGUMENT

### Input.pressed

`L.Input.pressed(button:PadButton) -> boolean`

Return true on the transition from up to down. Repeated reads in this tick agree.

- Permission `input.read`
- Allowed in tick
- Additional errors INVALID_ARGUMENT

### Input.released

`L.Input.released(button:PadButton, whileUp:boolean?) -> boolean`

By default detect the down to up edge. With whileUp true read the current up state on each routed tick. Both return false while input is unavailable.

- Permission `input.read`
- Allowed in tick
- Additional errors INVALID_ARGUMENT

### Input.repeatPressed

`L.Input.repeatPressed(button:PadButton, delayMs:integer?, intervalMs:integer?) -> boolean`

Fire on press, then after a delay of 100..2000 ms and every 33..1000 ms. Defaults are 350 and 90. At most one pulse per tick.

- Permission `input.read`
- Allowed in tick
- `delayMs` 100 to 2000 inclusive
- `intervalMs` 33 to 1000 inclusive
- Additional errors INVALID_ARGUMENT

### Input.stick

`L.Input.stick(stick:PadStick, deadZone:number?) -> Vec2`

Read a vector with length at most 1, positive right and down. Apply a radial dead zone of 0..0.95 and rescale. Default 0.15.

- Permission `input.read`
- Allowed in tick
- `deadZone` 0 to 0.95 inclusive
- Additional errors INVALID_ARGUMENT

### Input.trigger

`L.Input.trigger(trigger:PadTrigger) -> number`

Read normalized analog travel from 0 released to 1 fully pressed.

- Permission `input.read`
- Allowed in tick
- Additional errors INVALID_ARGUMENT
