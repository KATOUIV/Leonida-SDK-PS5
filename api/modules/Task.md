# Task

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Nonblocking typed requests. A pending request does not imply a successful change.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Task.cancel

`L.Task.cancel(task:Task<T>) -> boolean`

Request cancellation before commit. False means completion or commit already won. Observe the terminal state.

- Permission `baseline`
- Allowed in tick, stop
- Additional errors STALE_HANDLE, NOT_OWNED

### Task.result

`L.Task.result(task:Task<T>) -> T`

Consume one terminal result exactly once. Pending returns NOT_READY. Terminal errors propagate the originating operation's error.

- Permission `baseline`
- Allowed in tick
- Additional errors NOT_READY, STALE_HANDLE, NOT_OWNED, CANCELLED, TIMEOUT

### Task.status

`L.Task.status(task:Task<T>) -> TaskState`

Inspect without consuming. The latest 64 completed but unread results are retained per VM.

- Permission `baseline`
- Allowed in tick
- Additional errors STALE_HANDLE, NOT_OWNED
