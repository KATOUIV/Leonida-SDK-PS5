# Animation

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Interruptible animation playback. A lease ends automatically when playback finishes.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Animation.current

`L.Animation.current(ped:PedRef, layer:AnimationLayer) -> AnimationState?`

Read the current public animation on a layer, or nil when unknown.

- Permission `animation.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Animation.play

`L.Animation.play(ped:PedRef, spec:AnimationSpec) -> Task<Lease>`

Load a compatible clip and start playback on an owned character. Root motion is disabled.

- Permission `animation.play`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, NOT_FOUND, STALE_HANDLE, NOT_OWNED, BUSY, CONFLICT, LIMIT, TIMEOUT

### Animation.playLocal

`L.Animation.playLocal(spec:AnimationSpec) -> Task<Lease>`

Play on the unseated local character. Ordinary movement or entering a vehicle cancels playback.

- Permission `animation.player`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, NOT_FOUND, NOT_READY, BUSY, CONFLICT, LIMIT, TIMEOUT

### Animation.seek

`L.Animation.seek(playback:Lease, progress:number) -> Task<boolean>`

Seek an owned non-player clip to normalized progress 0–1. Require its active playback lease.

- Permission `animation.play`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, UNSUPPORTED
