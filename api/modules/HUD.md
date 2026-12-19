# HUD

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Story HUD changes issued from ticks. Use the drawing modules for custom graphics.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### HUD.hide

`L.HUD.hide(parts:HudPart[]) -> Task<Lease>`

Hide 1–3 distinct supported HUD components while playing. Story prompts always take priority.

- Permission `hud.visibility`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, DENIED, UNSUPPORTED, LIMIT, CONFLICT

### HUD.notify

`L.HUD.notify(message:string, tone:NoticeTone?, durationMs:integer?) -> Task<boolean>`

Queue a notice of 1–160 characters for 1000–8000 ms, default info and 3000 ms. Maximum three per ten seconds.

- Permission `hud.notify`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, LIMIT, BUSY

### HUD.prompt

`L.HUD.prompt(message:string) -> Task<Lease>`

Display a single attributed prompt of 1–96 characters until release.

- Permission `hud.notify`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, CONFLICT, LIMIT

### HUD.updatePrompt

`L.HUD.updatePrompt(prompt:Lease, message:string) -> Task<boolean>`

Replace text of an owned prompt, 1–96 characters. Maximum four updates per second.

- Permission `hud.notify`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, LIMIT
