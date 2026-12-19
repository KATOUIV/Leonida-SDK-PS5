# Storage

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Private installed-package settings. A write is durable only after the task succeeds.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Storage.get

`L.Storage.get(key:string) -> Json?`

Read a detached copy of the last committed value. Missing returns nil without error.

- Permission `storage.read`
- Allowed in start, tick
- Additional errors IO

### Storage.keys

`L.Storage.keys() -> string[]`

List committed keys sorted by ascending ASCII bytes.

- Permission `storage.read`
- Allowed in start, tick
- Additional errors IO

### Storage.remove

`L.Storage.remove(key:string) -> Task<boolean>`

Atomically remove one key. Result false means it was already absent.

- Permission `storage.write`
- Allowed in tick
- Additional errors BUSY, IO

### Storage.set

`L.Storage.set(key:string, value:Json) -> Task<boolean>`

Atomically replace a value up to 64 KiB. Success returns true. Concurrent writes to the same key are refused.

- Permission `storage.write`
- Allowed in tick
- Additional errors BUSY, IO
