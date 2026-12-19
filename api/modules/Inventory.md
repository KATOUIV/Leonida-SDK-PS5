# Inventory

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Temporary item loans isolated from persistent player inventory and story progression.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Inventory.consume

`L.Inventory.consume(loan:Lease, count:integer?) -> Task<boolean>`

Use 1–99 remaining loaned consumables, default 1. Fail atomically if the loan has insufficient units.

- Permission `inventory.grant`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, UNSUPPORTED, NOT_READY

### Inventory.count

`L.Inventory.count(ped:PedRef, item:string) -> integer`

Read available quantity, including loans. Return zero for an absent known item.

- Permission `inventory.read`
- Allowed in tick, draw
- Additional errors INVALID_ARGUMENT, NOT_FOUND, STALE_HANDLE, NOT_OWNED

### Inventory.equip

`L.Inventory.equip(ped:PedRef, item:string) -> Task<Lease>`

Equip an available compatible hand item temporarily. A manual selection ends the lease.

- Permission `inventory.equip`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, NOT_FOUND, STALE_HANDLE, NOT_OWNED, DENIED, CONFLICT, LIMIT

### Inventory.equipped

`L.Inventory.equipped(ped:PedRef) -> InventoryEntry?`

Read the active public hand item, or nil if absent or private.

- Permission `inventory.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE, NOT_OWNED

### Inventory.items

`L.Inventory.items(ped:PedRef, category:ItemCategory?) -> InventoryEntry[]`

Read public entries in name order, optionally filtered by category. Maximum 128, never silently truncated.

- Permission `inventory.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE, NOT_OWNED, LIMIT

### Inventory.lend

`L.Inventory.lend(ped:PedRef, item:string, count:integer?) -> Task<Lease>`

Lend 1–99 compatible items, default 1. Restore only unspent units. A loan cannot be sold, stored or traded.

- Permission `inventory.grant`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, NOT_FOUND, STALE_HANDLE, NOT_OWNED, DENIED, LIMIT, CONFLICT
