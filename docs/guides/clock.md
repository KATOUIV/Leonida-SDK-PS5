# Clock v1

[Clock v1](../../spec/clock-v1.json) extends [Canvas v6](canvas-v6.md) with one story action. This experimental profile offers 110 operations, 17 permissions and 31 discovery aliases. [Pursuit v1](pursuit.md) is a separate branch. Choose one target and give your coding assistant the matching reference, such as [llms-clock.txt](../../llms-clock.txt). Game support is unverified.

## Moving the clock forward

Call `World.advance(seconds)` **once on a new input edge**, from a tick callback. Supply an integer from 1 through 86400. The `world.time` grant covers both slow motion and clock advancement in this profile. Recheck permission when changing profiles. Check `SDK.supports("World.advance")` before offering the action.

- A request returns a `Task<boolean>` or an immediate error. Keep at most one outstanding request. On later ticks, wait until `Task.status(task)` leaves `pending`, consume `Task.result(task)` once and clear the handle. Only a successful result of `true` confirms the advance.
- `World.clock()` requires `world.read`. It reports the observed hour, minute and second. It contains no date. At 23:30 a 3600 second change crosses midnight. After 86400 seconds the time of day looks identical. The host needs independent date confirmation for that transition.
- A successful time change persists. Stopping a script or cancelling a task cannot rewind an applied change. If confirmation is lost, **do not retry automatically**. Wait for fresh observations and a new user decision.

| Result | Handling |
|---|---|
| `INVALID_ARGUMENT` | Reject zero, fractions, negatives and values above a day. |
| `DENIED`, `UNSUPPORTED` | Keep the display read-only if its grants remain available. |
| `NOT_READY`, `STALE_HANDLE` | Wait for a current, living player and valid clock data. |
| `CONFLICT` | A frozen clock, synchronization, another clock change or an override can block the action, even after submission. |
| `CANCELLED`, `TIMEOUT` | Forget the handle. The change might already have happened. |

A host must explicitly support advancement, track requests individually, prevent replay and confirm the resulting date and time. A host that only supports slow motion should leave this operation unavailable. See the [adapter](../../runtime/story.lua) and [host tests](../../tests/runtime/clock_host.lua).

## Try Hourglass

[Hourglass](../../examples/hourglass/main.lua) shows a 24-hour dial with midnight at the bottom and noon at the top. Daylight here means 06:00 through 17:59. With **R1 released**, hold **L1 + L2** and press **D-pad Down** once to request an hour. Release Down before requesting another. Holding R1 leaves Down available for the stopwatch reset. The panel uses 21 drawing commands by day and 22 at night. See the [shared shortcut test](session.md#check-shortcuts).

```sh
python3 tools/sdk.py check examples/hourglass --profile clock-v1
python3 tools/sdk.py context --profile clock-v1 --package examples/hourglass --operation World.advance --operation World.clock
```

Read the [simulator guide](simulator.md) and review all code, dependencies and the interpreter before running trusted examples. The offline simulator runs with your interpreter's system privileges.

```sh
python3 tools/simulate.py examples/hourglass --profile clock-v1 --trusted --interpreter lua5.4 --fixture fixtures/hourglass.json --out build/hourglass.json
python3 tools/render.py build/hourglass.json --frame 2 --out build/hourglass.svg
```

The [fixture](../../fixtures/hourglass.json) starts at 23:30. Frame 2 confirms 00:30. Holding the shortcut causes no further change. A second successful request starts at 11:45. The remaining cases cover an existing override, an override that appears during a request and the loss of `world.time`. In the simulator `world.clockOverride` stays active until cleared. It freezes automatic progression. An explicit `world.clock` sample can still update the observed time.
