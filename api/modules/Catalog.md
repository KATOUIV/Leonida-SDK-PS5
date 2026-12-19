# Catalog

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Discover compatible game content by public name. Results are immutable metadata for the selected host profile.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Catalog.browse

`L.Catalog.browse(kind:AssetKind, prefix:string?, cursor:string?) -> CatalogPage`

Filter public IDs by an optional case-sensitive prefix of at most 64 bytes. A cursor must match this query and generation.

- Permission `baseline`
- Allowed in start, tick
- Additional errors STALE_HANDLE

### Catalog.find

`L.Catalog.find(kind:AssetKind, id:string) -> AssetInfo?`

Return the exact public ID if this profile offers it. Missing entries are ordinary absence.

- Permission `baseline`
- Allowed in start, tick
- Additional errors none declared
