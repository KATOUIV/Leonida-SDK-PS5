# Ped

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Characters in the streamed world. Commands require an owned non-player character.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Ped.dress

`L.Ped.dress(ped:PedRef, pieces:OutfitChoice[]) -> Task<Lease>`

Apply 1–16 compatible items atomically, one per slot. Stream missing clothing before publication.

- Permission `ped.write`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, NOT_FOUND, STALE_HANDLE, NOT_OWNED, CONFLICT, LIMIT, TIMEOUT

### Ped.entity

`L.Ped.entity(ped:PedRef) -> EntityRef`

Convert to a common reference without changing identity.

- Permission `ped.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Ped.heal

`L.Ped.heal(ped:PedRef, points:integer?) -> Task<boolean>`

Restore 1–100000 points up to maximum or fill when omitted. Cannot resurrect.

- Permission `ped.write`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, NOT_READY

### Ped.isRagdoll

`L.Ped.isRagdoll(ped:PedRef) -> boolean`

Read whether physics currently controls the character.

- Permission `ped.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE, NOT_READY

### Ped.outfit

`L.Ped.outfit(ped:PedRef) -> OutfitChoice[]`

Read public clothing items in stable slot order. Unknown items are omitted.

- Permission `ped.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Ped.protect

`L.Ped.protect(ped:PedRef) -> Task<Lease>`

Suppress ordinary damage for this character.

- Permission `ped.write`
- Allowed in tick
- Additional errors STALE_HANDLE, NOT_OWNED, CONFLICT, LIMIT

### Ped.ragdoll

`L.Ped.ragdoll(ped:PedRef, durationMs:integer) -> Task<boolean>`

Request a fall for 100–5000 ms on an unseated character. Complete when physics takes over.

- Permission `ped.write`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, BUSY

### Ped.seat

`L.Ped.seat(ped:PedRef) -> integer?`

Read the confirmed seat index or nil. Driver is zero.

- Permission `ped.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Ped.spawn

`L.Ped.spawn(spec:PedSpawn) -> Task<PedRef>`

Stream a model and create a character on clear walkable ground within 150 m. Maximum 12 live per mod.

- Permission `ped.spawn`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, NOT_FOUND, DENIED, LIMIT, BUSY, TIMEOUT

### Ped.vehicle

`L.Ped.vehicle(ped:PedRef) -> VehicleRef?`

Read the occupied vehicle, or nil on foot or while changing seats.

- Permission `ped.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Ped.vitals

`L.Ped.vitals(ped:PedRef) -> VitalStats`

Read health and any available armour data in points.

- Permission `ped.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE, NOT_READY
