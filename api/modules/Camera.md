# Camera

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Snapshot projection and one interruptible scripted view.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Camera.activate

`L.Camera.activate(view:CameraView, blendMs:integer?) -> Task<Lease>`

Take the camera at a clear position within 100 m of the player. Blend 0–3000 ms, default 300.

- Permission `camera.control`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, NOT_READY, DENIED, CONFLICT, LIMIT

### Camera.follow

`L.Camera.follow(target:EntityRef, offset:Vec3, fov:number?) -> Task<Lease>`

Follow the player or an owned entity. Local offset length 0.5–25 m, FOV 20–100 degrees, default 60.

- Permission `camera.control`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, CONFLICT, LIMIT

### Camera.path

`L.Camera.path(keys:CameraKey[]) -> Task<Lease>`

Play 2–32 keyframes at strictly increasing offsets beginning at zero. End the lease after the final key.

- Permission `camera.control`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, NOT_READY, DENIED, CONFLICT, LIMIT

### Camera.project

`L.Camera.project(position:Vec3) -> CameraProjection?`

Project into normalized viewport coordinates. Return nil behind the near plane. Does not test occlusion.

- Permission `camera.read`
- Allowed in tick, draw
- Additional errors INVALID_ARGUMENT, NOT_READY

### Camera.ray

`L.Camera.ray(point:Vec2) -> CameraRay`

Convert a normalized point within [0,1]² to a world ray.

- Permission `camera.read`
- Allowed in tick, draw
- Additional errors INVALID_ARGUMENT, NOT_READY

### Camera.update

`L.Camera.update(camera:Lease, view:CameraView, blendMs:integer?) -> Task<boolean>`

Retarget a fixed camera lease over 0–3000 ms, default zero. Complete when accepted.

- Permission `camera.control`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, BUSY

### Camera.view

`L.Camera.view() -> CameraView`

Read the active camera including any committed blend.

- Permission `camera.read`
- Allowed in tick, draw
- Additional errors NOT_READY
