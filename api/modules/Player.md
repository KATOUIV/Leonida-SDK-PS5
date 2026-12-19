# Player

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Local story character. Mutations bind to the character active at submission and cannot follow a character switch.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Player.clearPursuit

`L.Player.clearPursuit() -> Task<boolean>`

End the current ordinary pursuit and clear its visible stars. Protected story pursuits are refused.

- Permission `player.wanted`
- Allowed in tick
- Additional errors NOT_READY, STALE_HANDLE, DENIED, TIMEOUT

### Player.enter

`L.Player.enter(vehicle:VehicleRef, seat:integer?) -> Task<boolean>`

Enter a free seat of a mod-owned vehicle within 15 m, default driver 0. Check seat and occupancy again on arrival.

- Permission `player.seat`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, BUSY, TIMEOUT

### Player.hasControl

`L.Player.hasControl() -> boolean`

True only while ordinary character controls are available. This is a snapshot, not an execution guarantee.

- Permission `player.read`
- Allowed in tick, draw
- Additional errors none declared

### Player.heal

`L.Player.heal(points:integer?) -> Task<boolean>`

Restore 1–100000 health points or fill to the current maximum when omitted. Never resurrect.

- Permission `player.health`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, NOT_READY, STALE_HANDLE

### Player.invincible

`L.Player.invincible() -> Task<Lease>`

Suppress ordinary damage until release. Scripted story failures and transitions remain authoritative.

- Permission `player.protect`
- Allowed in tick
- Additional errors NOT_READY, STALE_HANDLE, LIMIT, CONFLICT

### Player.leaveVehicle

`L.Player.leaveVehicle() -> Task<boolean>`

Exit a stopped vehicle onto verified walkable ground. No ejection or midair exit.

- Permission `player.seat`
- Allowed in tick
- Additional errors NOT_READY, STALE_HANDLE, BUSY, TIMEOUT

### Player.limitWanted

`L.Player.limitWanted(maximum:integer) -> Task<Lease>`

Cap new pursuit levels at 0 through the current story maximum. Does not erase existing pursuit history.

- Permission `player.wanted`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, NOT_READY, CONFLICT, LIMIT

### Player.ped

`L.Player.ped() -> PedRef?`

Return the active character or nil while unavailable.

- Permission `player.read`
- Allowed in tick, draw
- Additional errors none declared

### Player.position

`L.Player.position() -> Vec3?`

Read the current character position in metres, including while seated.

- Permission `player.read`
- Allowed in tick, draw
- Additional errors none declared

### Player.pursuit

`L.Player.pursuit() -> PursuitState?`

Read the current pursuit state or nil when no character is active.

- Permission `player.read`
- Allowed in tick, draw
- Additional errors none declared

### Player.restoreArmour

`L.Player.restoreArmour(points:integer?) -> Task<boolean>`

Restore 1–100000 armour points, capped at the equipped maximum. Omit to fill. No armour is granted.

- Permission `player.health`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, NOT_READY, STALE_HANDLE, NOT_FOUND

### Player.restrict

`L.Player.restrict(controls:PlayerControl[], durationMs:integer) -> Task<Lease>`

Block 1–5 distinct gameplay groups for 1–10000 ms or until release, whichever comes first.

- Permission `player.control`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, NOT_READY, CONFLICT, LIMIT

### Player.seat

`L.Player.seat() -> integer?`

Return the occupied seat index, zero for driver, or nil on foot or in transit.

- Permission `player.read`
- Allowed in tick, draw
- Additional errors none declared

### Player.suppressRagdoll

`L.Player.suppressRagdoll() -> Task<Lease>`

Prevent new ordinary ragdolls until release. Existing falls are unaffected.

- Permission `player.protect`
- Allowed in tick
- Additional errors NOT_READY, STALE_HANDLE, LIMIT, CONFLICT

### Player.teleport

`L.Player.teleport(position:Vec3, options:TeleportOptions?) -> Task<boolean>`

Move to a verified dry floor near the supplied coordinates. Reject unsafe destinations, passenger seats and occupied passenger cabins.

- Permission `player.teleport`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, NOT_READY, STALE_HANDLE, DENIED, CONFLICT, TIMEOUT

### Player.teleportToWaypoint

`L.Player.teleportToWaypoint() -> Task<boolean>`

Travel to dry ground at the current waypoint within 2500 ms. Include a vehicle only when driving. Recheck the marker and occupant before moving.

- Permission `player.teleport`
- Allowed in tick
- Additional errors NOT_FOUND, NOT_READY, STALE_HANDLE, DENIED, CONFLICT, TIMEOUT

### Player.vehicle

`L.Player.vehicle() -> VehicleRef?`

Return the vehicle occupied in the latest snapshot. Nil means no confirmed seat.

- Permission `player.read`
- Allowed in tick, draw
- Additional errors none declared

### Player.vitals

`L.Player.vitals() -> VitalStats?`

Read local health and any available armour data. Returns nil without a usable sample.

- Permission `player.read`
- Allowed in tick, draw
- Additional errors none declared
