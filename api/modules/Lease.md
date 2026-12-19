# Lease

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Scoped ownership of a reversible change. Releasing a lease never rolls back another owner's newer change.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Lease.active

`L.Lease.active(lease:Lease, issuer:string?) -> boolean`

Inspect ownership. A released or superseded lease is inactive. An optional case-sensitive issuing module such as Blip must match or the call returns INVALID_ARGUMENT.

- Permission `baseline`
- Allowed in tick, draw
- Additional errors NOT_OWNED, STALE_HANDLE

### Lease.release

`L.Lease.release(lease:Lease, issuer:string?) -> boolean`

Release once. Repeating returns false. If the optional case-sensitive issuing module such as Blip differs, return INVALID_ARGUMENT without touching the lease.

- Permission `baseline`
- Allowed in tick, stop
- Additional errors NOT_OWNED, STALE_HANDLE
