# Physics

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Motion snapshots and bounded simulation controls. Story characters cannot receive scripted forces.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Physics.force

`L.Physics.force(entity:EntityRef, force:Vec3, durationMs:integer, space:ForceSpace?) -> Task<Lease>`

Apply up to 10000 N for 1–3000 ms. Acceleration is capped at 20 m/s². Default world.

- Permission `physics.write`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, UNSUPPORTED, CONFLICT, LIMIT

### Physics.freeze

`L.Physics.freeze(entity:EntityRef) -> Task<Lease>`

Hold the current pose temporarily. Restore prior mobility without replaying saved velocity.

- Permission `physics.write`
- Allowed in tick
- Additional errors STALE_HANDLE, NOT_OWNED, BUSY, CONFLICT, LIMIT

### Physics.gravity

`L.Physics.gravity(entity:EntityRef, scale:number) -> Task<Lease>`

Set gravity multiplier 0–2 on one supported physical body.

- Permission `physics.write`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, UNSUPPORTED, CONFLICT, LIMIT

### Physics.impulse

`L.Physics.impulse(entity:EntityRef, impulse:Vec3, space:ForceSpace?) -> Task<boolean>`

Apply a centre-of-mass impulse in N·s. Maximum magnitude 10000 and predicted speed change 15 m/s. Default world.

- Permission `physics.write`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, UNSUPPORTED, LIMIT, BUSY

### Physics.mass

`L.Physics.mass(entity:EntityRef) -> number?`

Read kilograms or nil for non-physical or unsupported entities.

- Permission `physics.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Physics.motion

`L.Physics.motion(entity:EntityRef) -> MotionState`

Read motion and contact from the latest completed simulation step.

- Permission `physics.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Physics.setVelocity

`L.Physics.setVelocity(entity:EntityRef, velocity:Vec3) -> Task<boolean>`

Set world velocity once. Maximum magnitude 60 m/s.

- Permission `physics.write`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, UNSUPPORTED, BUSY
