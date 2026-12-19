# Native

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Inspect reviewed aliases for typed operations. There is no generic invocation API. Motion v1 lists two animation aliases. Canvas v4 includes those two among 22 aliases. Status v1 preserves all 22 and adds seven for a total of 29. Game verification is pending.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Native.aliases

`L.Native.aliases(operation:string) -> string[]`

List published aliases in ascending order for one public SDK operation. Unknown names yield an empty list.

- Permission `baseline`
- Allowed in start, tick
- Additional errors none declared

### Native.describe

`L.Native.describe(name:string) -> NativeInfo?`

Resolve one exact public symbolic alias. Unknown and unpublished names return nil without an error.

- Permission `baseline`
- Allowed in start, tick
- Additional errors none declared
