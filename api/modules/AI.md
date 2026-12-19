# AI

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

One movement directive per owned character. Never redirects ambient crowds, mission actors or the player.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### AI.driveTo

`L.AI.driveTo(ped:PedRef, destination:Vec3, options:TravelOptions?) -> Task<boolean>`

Drive an owned vehicle already occupied as driver along public roads. Refuse player passengers. Complete on arrival.

- Permission `ai.command`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, NOT_FOUND, BUSY, TIMEOUT

### AI.enter

`L.AI.enter(ped:PedRef, vehicle:VehicleRef, seat:integer) -> Task<boolean>`

Walk to and enter a free zero-based seat of an owned vehicle within 15 m. Never replace an occupant.

- Permission `ai.command`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, BUSY, TIMEOUT

### AI.follow

`L.AI.follow(ped:PedRef, target:PedRef, distance:number?) -> Task<Lease>`

Follow the local character or another owned character on foot at 1–15 m, default 3. Refuse cycles.

- Permission `ai.command`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, CONFLICT, LIMIT

### AI.leave

`L.AI.leave(ped:PedRef) -> Task<boolean>`

Exit a stopped owned vehicle when safe ground is available.

- Permission `ai.command`
- Allowed in tick
- Additional errors STALE_HANDLE, NOT_OWNED, BUSY, TIMEOUT

### AI.patrol

`L.AI.patrol(ped:PedRef, points:Vec3[], speed:number?) -> Task<Lease>`

Walk a loop through 2–16 reachable local points. Speed 0.5–6 m/s, default 1.5. Stop on lost navigation.

- Permission `ai.command`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, NOT_FOUND, CONFLICT, LIMIT, TIMEOUT

### AI.state

`L.AI.state(ped:PedRef) -> AiState?`

Read the calling mod’s current intent or nil if idle.

- Permission `ai.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE, NOT_OWNED

### AI.waitAt

`L.AI.waitAt(ped:PedRef, durationMs:integer) -> Task<Lease>`

Wait at the current position for 100–60000 ms or until released.

- Permission `ai.command`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, CONFLICT, LIMIT

### AI.walkTo

`L.AI.walkTo(ped:PedRef, destination:Vec3, options:TravelOptions?) -> Task<boolean>`

Walk to a destination reachable on foot within the local 150 m area. Complete on arrival.

- Permission `ai.command`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, NOT_FOUND, BUSY, TIMEOUT
