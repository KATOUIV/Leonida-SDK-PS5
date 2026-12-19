# Blip

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Map markers live for the lifetime of their leases.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Blip.move

`L.Blip.move(marker:Lease, position:Vec3) -> Task<boolean>`

Move a fixed marker owned by this mod. Tracked markers follow their target.

- Permission `blip.write`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, UNSUPPORTED

### Blip.place

`L.Blip.place(position:Vec3, style:BlipStyle) -> Task<Lease>`

Place one marker at world coordinates. Maximum 24 per mod including tracked markers.

- Permission `blip.write`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, LIMIT, CONFLICT

### Blip.restyle

`L.Blip.restyle(marker:Lease, style:BlipStyle) -> Task<boolean>`

Replace an owned marker style atomically.

- Permission `blip.write`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED

### Blip.track

`L.Blip.track(target:EntityRef, style:BlipStyle) -> Task<Lease>`

Track a public streamed entity until the target is lost or the marker is released.

- Permission `blip.write`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, LIMIT, CONFLICT
