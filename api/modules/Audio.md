# Audio

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Public sound effects. Playback follows player mute and volume settings.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Audio.fade

`L.Audio.fade(loop:Lease, volume:number, durationMs:integer) -> Task<boolean>`

Fade an owned loop to volume 0–1 over 0–5000 ms. Complete after the fade. Zero leaves the lease active.

- Permission `audio.play`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, BUSY

### Audio.follow

`L.Audio.follow(cue:string, target:EntityRef, options:AudioOptions?) -> Task<Lease>`

Loop a cue on the local character or an owned target while it remains streamed.

- Permission `audio.play`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, NOT_FOUND, LIMIT, TIMEOUT

### Audio.loopAt

`L.Audio.loopAt(cue:string, position:Vec3, options:AudioOptions?) -> Task<Lease>`

Loop a loopable cue at a fixed point within 100 m until released.

- Permission `audio.play`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, NOT_FOUND, UNSUPPORTED, CONFLICT, LIMIT, TIMEOUT

### Audio.play

`L.Audio.play(cue:string, options:AudioOptions?) -> Task<boolean>`

Play a non-spatial one-shot cue. Complete at accepted start. Radius must be absent.

- Permission `audio.play`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, NOT_FOUND, LIMIT, TIMEOUT

### Audio.playAt

`L.Audio.playAt(cue:string, position:Vec3, options:AudioOptions?) -> Task<boolean>`

Play a positional cue within 100 m. Maximum eight concurrent one-shots.

- Permission `audio.play`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, NOT_FOUND, LIMIT, TIMEOUT
