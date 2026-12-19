# Entity

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Common identity, transforms and lifecycle. Entity references never imply permission to mutate.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Entity.asObject

`L.Entity.asObject(entity:EntityRef) -> ObjectRef?`

Narrow to a prop or return nil for a different family.

- Permission `entity.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Entity.asPed

`L.Entity.asPed(entity:EntityRef) -> PedRef?`

Narrow to a character or return nil for a different family.

- Permission `entity.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Entity.asVehicle

`L.Entity.asVehicle(entity:EntityRef) -> VehicleRef?`

Narrow to a vehicle or return nil for a different family.

- Permission `entity.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Entity.attach

`L.Entity.attach(child:ObjectRef, parent:EntityRef, attachment:Attachment) -> Task<Lease>`

Attach an owned prop to an owned parent. Require an acyclic chain of depth at most four and offsets within 10 m.

- Permission `entity.move`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_FOUND, NOT_OWNED, CONFLICT, LIMIT

### Entity.bounds

`L.Entity.bounds(entity:EntityRef) -> Bounds3?`

Read local bounds or nil while dimensions are unavailable.

- Permission `entity.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Entity.exists

`L.Entity.exists(entity:EntityRef) -> boolean`

Return false for an expired reference without attempting to resolve its former identity.

- Permission `entity.read`
- Allowed in tick, draw
- Additional errors none declared

### Entity.forward

`L.Entity.forward(entity:EntityRef) -> Vec3`

Read the unit forward direction, including vertical pitch.

- Permission `entity.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Entity.kind

`L.Entity.kind(entity:EntityRef) -> EntityKind`

Read the entity family.

- Permission `entity.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Entity.model

`L.Entity.model(entity:EntityRef) -> string?`

Read the public catalogue name, or nil when the model has no public entry.

- Permission `entity.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Entity.move

`L.Entity.move(entity:EntityRef, pose:Pose) -> Task<boolean>`

Move an unattached owned entity within 150 m of the player after checking clearance. Refuse occupied vehicles.

- Permission `entity.move`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, BUSY, TIMEOUT

### Entity.offset

`L.Entity.offset(entity:EntityRef, localPoint:Vec3) -> Vec3`

Convert local right, forward and up offsets in metres to a world point. Each component is within ±1000 m.

- Permission `entity.read`
- Allowed in tick, draw
- Additional errors INVALID_ARGUMENT, STALE_HANDLE

### Entity.opacity

`L.Entity.opacity(entity:EntityRef, alpha:integer) -> Task<Lease>`

Override opacity from 0 to 255. Refuse characters or vehicles currently transporting the player.

- Permission `entity.appearance`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, CONFLICT, LIMIT

### Entity.owned

`L.Entity.owned(entity:EntityRef) -> boolean`

True only for a live entity created by the calling mod.

- Permission `entity.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Entity.pose

`L.Entity.pose(entity:EntityRef) -> Pose`

Read the current world pose.

- Permission `entity.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Entity.remove

`L.Entity.remove(entity:EntityRef) -> Task<boolean>`

Remove an owned entity after detaching dependants. Refuse occupied vehicles and entities claimed by story activity.

- Permission `entity.delete`
- Allowed in tick
- Additional errors STALE_HANDLE, NOT_OWNED, BUSY, DENIED

### Entity.same

`L.Entity.same(a:EntityRef, b:EntityRef) -> boolean`

Compare generation and identity. Two handles to the same live entity compare equal.

- Permission `entity.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Entity.visible

`L.Entity.visible(entity:EntityRef) -> boolean`

Read the visibility flag independently of camera occlusion.

- Permission `entity.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE
