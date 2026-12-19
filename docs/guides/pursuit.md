# Pursuit v1

**Simulation only.** [Pursuit v1](../../spec/pursuit-v1.json) extends [Canvas v6](canvas-v6.md) with two actions in the simulator. The profile declares 111 operations, 18 permissions and 31 discovery aliases. Give a coding assistant the [profile reference](../../llms-pursuit.txt). This profile cannot be exported to PS5. The [reference adapter](../../runtime/pursuit_host.lua) illustrates the independent eligibility checks a host would need.

## Separate observation, prevention and clearing

| Operation | Grant | When to use it |
|---|---|---|
| `Player.pursuit()` | `player.read` | Read `level` and `maximum` from a tick or draw callback. Missing observations yield `nil`. |
| `Player.limitWanted(maximum)` | `player.wanted` | From a tick, request a temporary ceiling for new stars. Choose an integer from 0 to 6 at or below the current maximum. Success returns a lease through the task. |
| `Player.clearPursuit()` | `player.wanted` | From a tick, request a one-time end to an ordinary pursuit. Consume the boolean task result. The current cap stays in place. |

A zero ceiling can coexist with three existing stars. Lowering a cap cannot erase an existing pursuit. Releasing it restores the prior ceiling if the mod still owns that change. Never request a second cap to approximate restoration. A clear has no undo and can be followed by a new pursuit.

Check `SDK.supports` and `SDK.has` for the relevant calls before acting. Handle the error on **submission and completion**. Consume the task result once. If a grant is withdrawn, a mission begins or the character changes, a retained handle may become inactive. Check `Lease.active` before displaying it. Release on disable and stop.

| Result | Response |
|---|---|
| `NOT_READY` | Wait for a living, controlled player, complete observations and a known ordinary-play state. Never treat missing data as zero. |
| `DENIED` | Respect the protected state or missing permission. Do not retry every tick. |
| `CONFLICT` | Another owner, a changed baseline or a replacement incident can invalidate the request. Recheck state before a new user action. |
| `INVALID_ARGUMENT` | Check integrality and the current maximum. |
| `STALE_HANDLE`, `CANCELLED` or `TIMEOUT` | Drop the old request and wait for fresh player input. |

## Run Truce

[Truce](../../examples/truce/main.lua) shows the current stars in amber and the ceiling in mint. It also declares `graphics.draw` and `input.read`. Hold L1 and R1, then tap Triangle to toggle a zero ceiling or Circle to request a clear. Simultaneous taps are ignored. These bindings belong to the example. They cannot reserve game controls.

```sh
python3 tools/sdk.py inspect examples/truce --profile pursuit-v1
python3 tools/sdk.py context --profile pursuit-v1 --package examples/truce --operation Player.limitWanted --operation Player.clearPursuit --operation Player.pursuit
```

Review the package, its dependencies and the simulator before running it with a trusted interpreter. The simulator runs with your account privileges and has no sandbox.

```sh
python3 tools/simulate.py examples/truce --profile pursuit-v1 --trusted --interpreter lua5.4 --fixture fixtures/truce.json --out truce.json
python3 tools/render.py truce.json --frame 2 --out truce.svg
```

The [20-frame scenario](../../fixtures/truce.json) supplies `snapshot.player.wanted` and `maxWanted` in every sample. The maximum is the underlying story value, even while a lease is active. For these simulated writes, supply both `snapshot.player.mission=false` and `snapshot.player.ordinaryPursuit=true`. A mission or protected pursuit produces `DENIED`. Missing evidence produces `NOT_READY`. A read alone needs neither flag.

To model a replacement, set `player.pursuitId` and `player.limitRevision` to positive integers up to 2,147,483,647. Change the incident ID between submission and completion to reject a stale clear. Change the baseline revision to invalidate the old cap even if the visible maximum is unchanged. Omit both throughout a simple scenario with no replacements.

- Frame 2 shows three stars and a zero cap. Frame 3 attempts to raise the level to five. Three remain.
- Frame 5 confirms a clear. Frame 6 stays at zero. Frame 7 releases the lease. Frame 8 observes the baseline of five again.
- Frames 10 and 12 demonstrate a mission and missing evidence respectively.
- Frame 16 changes the underlying maximum to four. The old lease expires. Frame 19 loses permission and restores the new baseline of four.

## Trusted host integration

The optional adapter is host code. Mod authors only call the public SDK. A host that lacks the required observations must omit the adapter. Then `SDK.supports` returns false for both actions. A simulated mission flag alone cannot authorize a game action.

Create one authority per shared world. Supply its install function as `config.story.pursuit` to every participating instance. Serialize calls on the trusted host and keep the returned retry function alive across mod shutdown. The driver has four synchronous operations.

| Driver function | Contract |
|---|---|
| `read()` | Return a current, independent observation with a positive local `ped` generation, `level` and `maximum` from 0 to 6, and positive integer `revision` and `incident` generations. The cap revision changes on every ownership or baseline change, even for equal visible values. The incident generation changes when a pursuit ends or is replaced. |
| `limit(ped, revision, target, receipt)` | Recheck authority, actor and revision atomically. Save the exact previous state under this opaque receipt, apply the cap, and return a fresh revision or an error. Leave existing stars alone. |
| `restore(receipt)` | Compare ownership and restore the exact saved state only if still owned. Return true after verified restoration, a superseding change or a confirmed no-op. On transient failure retain the receipt and return false. |
| `clear(ped, revision, incident)` | Check current authority, actor, cap revision and incident atomically. Clear only the same ordinary pursuit. Confirm completion and return true, or return an error. |

Every observation must confirm `mission=false`, `ordinary=true`, `control=true` and `blocked=false` separately. Unknown evidence prevents a write. The operation must recheck those conditions at commit. A controller conflict sets `blocked=true`. The adapter verifies results by reading again. While restoration remains unconfirmed, it blocks new changes. The host must call the retry function during teardown until cleanup completes, including when there are no remaining packages. A real host also needs independent recovery for interruption outside script execution.

See the [shared authority test](../../tests/runtime/pursuit_host.lua) for cancellation, two owners, protected incidents, a failed write, a replacement with an identical visible cap and a failed first restoration.
