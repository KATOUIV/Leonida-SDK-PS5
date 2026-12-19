# Save and reload mod settings

**Experimental profile · public beta 0.1.0 · PS5 story mode.** [Settings v1](../../spec/settings-v1.json) keeps all 68 [Canvas v3](canvas-v3.md) operations and adds four storage operations, for **72 operations**. Use them for preferences, counters and other small values.

## Check the example without running it

From the SDK root, use Python 3.10+ and the standard library. The [inspector](inspect.md) prints a JSON report. The checker validates the package against the selected profile.

```sh
python3 tools/sdk.py inspect examples/settings --profile settings-v1
python3 tools/sdk.py check --profile settings-v1 examples/settings
```

The [trip counter](../../examples/settings/main.lua) reads the previous count and saves a new one. Its [manifest](../../examples/settings/manifest.json) requests both new permissions. Request only the ones your mod needs. Static checks cannot establish runtime grants or successful writes.

## Decide who owns the data

The [package contract](../design/packages.md#private-settings) ties private settings to the installed package ID. Only one active mod with a given ID may use its store. Resolve duplicate IDs before granting access. Give an independent fork a new ID.

Anyone can copy an ID or author string. Manually verify the owner, review the replacement code and check permission changes before approving an update that inherits saved data. Keep settings outside the package you distribute. Treat stored values as untrusted input, validate their type and range and include a format version if you expect migrations. Keep secrets out of settings and traces.

## Read and write values

| Call | Permission | Phase | Successful result |
|---|---|---|---|
| `L.Storage.keys()` | `storage.read` | Start or tick | Committed keys sorted by ascending ASCII bytes. |
| `L.Storage.get(key)` | `storage.read` | Start or tick | A detached copy of the committed value. A missing key returns `nil, nil`. |
| `L.Storage.set(key, value)` | `storage.write` | Tick | A task that returns `true` after atomic replacement. |
| `L.Storage.remove(key)` | `storage.write` | Tick | A task that returns `true` after deletion or `false` if the key was already absent. |

Check the second return value for an error first. A stored `false` is a valid value. Use a default only for a missing key after a successful read. A failed read can hide an existing value that a default write would overwrite.

Keys are names, never file paths. Use 1 to 64 ASCII letters, digits, periods, underscores or hyphens. The key `panel.units` names one value. A period creates no directory.

Store JSON-compatible booleans, finite numbers, UTF-8 strings, dense lists or objects with string keys. Omit nulls, embedded NUL, cycles, functions and SDK handles. For portability across languages, store exact integers outside ±9,007,199,254,740,991 as strings.

| Storage limit | Per value | Per package |
|---|---:|---:|
| Compact UTF-8 JSON | 64 KiB | 1 MiB including keys |
| Internal encoding | 128 KiB | 2 MiB |
| Nesting depth | 16 levels | — |
| Stored keys | — | 1,024 |

Both size limits apply independently. Allow room for encoding overhead. A write can return `LIMIT` even when its compact JSON fits. Reduce the amount of data before trying again.

## Wait for confirmation

Settings v1 attempts at most one queued change per mod per tick, in submission order. Pending operations can still be cancelled. Changes to a returned table stay in memory. There is no automatic save.

1. When a setting changes, keep the latest desired value locally. Group rapid changes into one save on a later tick.
2. Submit `set` or `remove` once. Handle immediate errors and retain the accepted task. While it is pending, reads still see the previous committed state.
3. On later ticks, check `L.Task.status(task)` until it leaves `pending`. Consume the terminal result once with `L.Task.result(task)`. The counter example calls `result` directly and waits for another tick on `NOT_READY`. Never wait in a loop.
4. Only after success should you report a save or read back the new state. If the setting changed again while the task was pending, save the newer value separately.

If a conflicting operation returns `BUSY`, let the outstanding task finish before deciding whether another write is needed. On `IO`, keep unsaved changes in memory for the current run and offer a deliberate retry. Avoid writing every tick.

Use `L.Task.cancel(task)` during tick to request cancellation before commit. A `false` result means completion or commit already won. Check the terminal result for `CANCELLED` or completion. Cancellation cannot undo committed work.

Stop and reload cancel uncommitted work. Saving in a stop handler is disallowed. A reload starts with fresh script state and the last committed settings. Discard old task handles and read the settings again at startup.

## Verify the counter in the simulator

**Simulation runs code with your system privileges and has no sandbox.** Personally review the [entire example](../../examples/settings/), all local dependencies, the [runtime](../../runtime/) and the [fixture](../../fixtures/settings.json). Use a trusted Lua 5.4 interpreter. Pass `--trusted` only after review. For unfamiliar source, stop at static inspection.

```sh
python3 tools/simulate.py examples/settings --profile settings-v1 --trusted --interpreter lua5.4 --fixture fixtures/settings.json --out counter.json
```

Check `events` for faults and look for `store.starts` in `counter.json`. The fixture starts at **7**. The first save commits **8** and logs `Counter committed 8`, the simulated reload reads **8**, and the second save commits **9**.

The [simulator](simulator.md) keeps the store only during that invocation. Running the command again starts at 7 from the unchanged fixture. This exercise checks the example's reload sequence. It cannot confirm persistence, isolation or recovery in a game.
