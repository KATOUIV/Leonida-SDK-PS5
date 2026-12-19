# Object

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Temporary props. Map buildings and protected mission objects cannot be replaced.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Object.collision

`L.Object.collision(object:ObjectRef, enabled:boolean) -> Task<Lease>`

Override collision for an owned prop. Enabling requires an unobstructed volume.

- Permission `object.write`
- Allowed in tick
- Additional errors STALE_HANDLE, NOT_OWNED, BUSY, CONFLICT, LIMIT

### Object.dynamic

`L.Object.dynamic(object:ObjectRef) -> boolean`

True for a physics-capable dynamic prop.

- Permission `object.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Object.entity

`L.Object.entity(object:ObjectRef) -> EntityRef`

Convert to a common reference.

- Permission `object.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Object.parent

`L.Object.parent(object:ObjectRef) -> EntityRef?`

Read the current attachment parent or nil.

- Permission `object.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Object.scale

`L.Object.scale(object:ObjectRef, factor:number) -> Task<Lease>`

Uniform visual scale 0.25–4 for non-colliding static props. Collision dimensions never change.

- Permission `object.write`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, UNSUPPORTED, CONFLICT, LIMIT

### Object.spawn

`L.Object.spawn(spec:ObjectSpawn) -> Task<ObjectRef>`

Create one prop in clear space within 150 m. Maximum 48 live props per mod.

- Permission `object.spawn`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, NOT_FOUND, LIMIT, BUSY, TIMEOUT
