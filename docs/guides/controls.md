# Controls v1

The experimental [controls-v1 profile](../../spec/controls-v1.json) adds `Input.focus()` and `Input.focused()` to [Status v1](status.md). It offers 101 operations and keeps the existing limits, including 16 active scripts, 16 MiB per script and 72 shared draw commands. Dial and Studio have limited story-mode checks. Full profile verification is pending.

Use focus for short interactions such as a color selector or a list of choices. It routes the digital controller snapshot to one SDK mod. By default the game, system and scripts outside the SDK still receive input. Never use focus to assume that the character, a vehicle or the camera has stopped responding. Keep the interaction brief and provide a clear exit. A passive HUD needs no focus.

[Analog v1](analog.md) extends the same routing to both sticks and trigger travel.

## Request and release

Declare both `input.read` and `input.focus` in the manifest. Add `graphics.draw` for a panel. Look up the two operations with `python3 tools/sdk.py show Input.focus --profile controls-v1` and `python3 tools/sdk.py show Input.focused --profile controls-v1`. The [authoring reference](../../llms-controls.txt) lists the available digital buttons.

1. In a tick callback, check grants and `Input.available()`. Request focus once on a distinct opening chord. Keep the returned task. Every mod can still see the opening chord on that tick.
2. On the next tick, check `Task.status(task)` and consume a terminal result once with `Task.result(task)`. A successful result is a lease. Require both `Lease.active(lease)` and `Input.focused()` before interpreting another button as a choice.
3. The first accepted request wins. Another request can complete with `CONFLICT`, including a duplicate from the same mod. Avoid retrying every tick. Keep the panel closed until a new explicit request. Handle immediate `DENIED`, `NOT_READY` and `LIMIT` errors too.
4. Release with `Lease.release(lease)` on apply, cancel, timeout or loss of the visible panel. Cancel an outstanding request with `Task.cancel(task)` and consume its terminal result while running. Keep cleanup in `Events.onStop` as well.
5. The lease becomes inactive immediately on release. The other mods see input again at the next snapshot. A held button stays suppressed for a returning reader until the button has been released and pressed again.

| Event | Expected behavior |
| --- | --- |
| A different mod owns focus | `Input.available()` is false. Button checks return false and `Input.heldMs` returns zero. The mod can still tick and draw. |
| Shared HUD rejects the entire panel | The session clears the mod’s active or pending reservation. Other readers can receive the next sample. Empty panels still require explicit release. |
| Controller loss | Release focus. Clear pressed, held, release and repeat history. A pending request can fail with `NOT_READY`. |
| Suspension or permission withdrawal | Discard the preview. Pending work may return `CANCELLED` or `DENIED`. Recheck the lease when input returns. |
| Stop, reload or fault | Ownership ends with the instance. A new instance must request its own lease. |

The SDK provides the routing and drawing primitives. The mod owns its layout, navigation, preferences, close behavior and timeout. This profile exposes digital button states, including digital L2 and R2. Analog sticks and analog trigger travel remain outside the profile.

## Menu controls

[Base Menu](../../examples/base-menu/main.luau) requests two independent options. Both default to false. Existing `Input.focus()` calls keep their original behavior. The options require a host with the menu controls extension. Older Lua4u v13 hosts accept the same package and ignore the options.

```lua
-- Inside onTick, once on the opening edge. Keep pending until the next tick.
pending = L.Input.focus({capture = true, sounds = true})
```

- **Capture** reserves D-pad directions, Cross and Circle while this mod has focus and its panel is visible. This keeps menu navigation from opening the phone. The original shortcut can still reach the game before focus is granted. Sticks, triggers, Options and system buttons stay available. Always offer a way out.
- **Sounds** requests a navigation, adjustment, select or back click when the script reads an active menu button with `Input.pressed` or `Input.repeatPressed`. Repeated reads in the same tick do not stack clicks. This option is separate from general audio playback. The desktop simulator is silent.
- **Close** releases the lease. A held button stays hidden until you release it. A skipped panel, lost controller, pause, stop or host interruption cancels capture. An empty draw list never reserves game buttons.

Consume the returned task and release its lease as shown in the example. Request new options when reopening. The menu's timeout is an example policy. Each mod owns its own timeout.

## Try Dial

[Dial](../../examples/dial/main.luau) is a five-color picker for its own HUD. Hold L1 and R1 and press Square to open it. Use left and right on the D-pad to preview a color. Cross applies it for this session. Circle cancels. Ten idle seconds close the picker and discard the preview. The closed badge costs five commands and the open picker uses at most 17.

```sh
python3 tools/sdk.py check examples/dial --profile controls-v1
python3 tools/sdk.py inspect examples/dial --profile controls-v1
```

Read the [simulator trust rules](simulator.md) and review all source before running the following commands with a trusted Luau interpreter.

```sh
python3 tools/simulate.py examples/dial --profile controls-v1 --trusted --interpreter luau --fixture fixtures/dial.json --out dial.json
python3 tools/render.py dial.json --frame 13 --out dial.svg
```

The [fixture](../../fixtures/dial.json) records 16 frames. Frame 1 shows a pending request, frame 4 commits Glacier and frame 6 keeps it after cancellation. Frames 8, 10 and 12 clear the display during suspension, disconnect and grant loss. Frame 13 shows Orchid with five seconds left. Frame 14 restores Glacier and frame 15 opens it again.

Use the [shared input session](session.md) to test competing menus across Lua and Luau. The single-package simulator runs one package at a time. The [two-instance test](../../tests/runtime/controls.lua) checks competing requests in both orders, release, cancellation, revocation and reacquisition. Combining saved frames with the [compositor](compose.md) checks layout and budget only.

## Try Studio

[Studio](../../examples/studio/main.luau) displays a small session clock. Hold R1 with L1 released and tap L3 in a safe area on foot. The game also receives these inputs. Use Up and Down to move and Cross to enter Appearance. Left and Right cycle four accents or adjust the strip opacity between 40% and 100%. Cross toggles Show clock. Circle returns to Display. Choose Apply to keep the preview until the script stops. Reset preview restores defaults without applying them. Circle on Display, losing focus, suspension or 30 seconds idle discards edits.

The panel uses 8–9 commands when collapsed and up to 32 while editing. It leaves space above the strip for game indicators where the safe area permits. Below 624 × 464 the script closes and releases input. Review the [fixture](../../fixtures/studio.json) and all code before running a trusted simulation.

```sh
python3 tools/sdk.py check examples/studio --profile controls-v1
python3 tools/simulate.py examples/studio --profile controls-v1 --trusted --interpreter luau --fixture fixtures/studio.json --out studio.json
python3 tools/render.py studio.json --frame 7 --out studio.svg
```

Frames 7, 9 and 12 show the opacity slider, the hidden clock and the applied strip. Frames 17 and 21 retain the applied settings after cancellation and timeout. Frames 26 and 27 check slider limits. Frames 28–36 cover pause, held buttons, insufficient room, permission loss and recovery.
