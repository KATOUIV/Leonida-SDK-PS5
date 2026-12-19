# World

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Public observations, environmental changes and bounded queries in story mode.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### World.advance

`L.World.advance(seconds:integer) -> Task<boolean>`

Advance the story clock by 1–86400 seconds once, with day rollover. Refuse under a clock override.

- Permission `world.time`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, NOT_READY, CONFLICT, DENIED

### World.clock

`L.World.clock() -> ClockTime`

Read the current story clock.

- Permission `world.read`
- Allowed in tick, draw
- Additional errors NOT_READY

### World.clockAt

`L.World.clockAt(time:ClockTime, frozen:boolean?) -> Task<Lease>`

Set story time and optionally hold it. Default running. Release restores the prior clock advanced by ordinary elapsed game time.

- Permission `world.time`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, NOT_READY, CONFLICT, LIMIT

### World.ground

`L.World.ground(position:Vec3, timeoutMs:integer?) -> Task<ProbeResult>`

Probe vertically downward from the given height. Timeout 100–5000 ms, default 1500. Reports water separately.

- Permission `world.query`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, BUSY, LIMIT, TIMEOUT

### World.nearby

`L.World.nearby(query:SpatialQuery) -> EntityRef[]`

Read streamed public entities in distance order. The query centre must be within 150 m of the player.

- Permission `world.read`
- Allowed in tick, draw
- Additional errors INVALID_ARGUMENT, NOT_READY, LIMIT

### World.raycast

`L.World.raycast(query:RayQuery) -> Task<ProbeResult>`

Return the first loaded collision along a bounded segment in the local streamed area.

- Permission `world.query`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_READY, LIMIT, TIMEOUT

### World.setWeather

`L.World.setWeather(weather:WeatherKind, transitionMs:integer?) -> Task<Lease>`

Blend to a supported category over 0–60000 ms, default 1000. Complete when the transition is accepted.

- Permission `world.weather`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, UNSUPPORTED, CONFLICT, LIMIT, DENIED

### World.slowMotion

`L.World.slowMotion(scale:number) -> Task<Lease>`

Temporarily scale simulation speed from 0.05 to 1. Host deadlines and callbacks use real time.

- Permission `world.time`
- Allowed in tick
- `scale` 0.05 to 1 inclusive
- Additional errors INVALID_ARGUMENT, NOT_READY, CONFLICT, LIMIT

### World.timeScale

`L.World.timeScale() -> number`

Read the effective simulation speed as a fraction of ordinary speed.

- Permission `world.read`
- Allowed in tick, draw
- Additional errors NOT_READY

### World.waypoint

`L.World.waypoint() -> Vec3?`

Read the active map marker or nil. Height is a hint and cannot establish a walkable surface.

- Permission `world.read`
- Allowed in tick, draw
- Additional errors none declared

### World.weather

`L.World.weather() -> WeatherState`

Read current public weather and transition progress.

- Permission `world.read`
- Allowed in tick, draw
- Additional errors NOT_READY
