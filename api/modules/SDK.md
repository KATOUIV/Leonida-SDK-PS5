# SDK

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Public host discovery. A capability and an implemented function are separate checks.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### SDK.has

`L.SDK.has(capability:string) -> boolean`

True only for a currently granted capability in the manifest. Unknown names return false.

- Permission `baseline`
- Allowed in start, tick, draw
- Additional errors none declared

### SDK.language

`L.SDK.language() -> string`

Return lua or luau for this VM.

- Permission `baseline`
- Allowed in start, tick, draw
- Additional errors none declared

### SDK.modId

`L.SDK.modId() -> string`

Return this installed package's public manifest ID.

- Permission `baseline`
- Allowed in start, tick, draw, stop
- Additional errors none declared

### SDK.supports

`L.SDK.supports(operation:string) -> boolean`

Test a public operation such as Vehicle.speed for host support independently of grants. Unknown names return false.

- Permission `baseline`
- Allowed in start, tick, draw
- Additional errors none declared

### SDK.version

`L.SDK.version() -> string`

Get the negotiated SDK version, not the mod version.

- Permission `baseline`
- Allowed in start, tick, draw, stop
- Additional errors none declared
