# Notices v1

The experimental [profile](../../spec/notices-v1.json) extends [Clock v1](clock.md) with three HUD commands. It contains 113 operations and 18 permissions. The [AI reference](../../llms-notices.txt) lists the available signatures. Pursuit controls stay separate. This guide targets local development with reviewed source.

## Add a prompt and a result

[Beacon](../../examples/beacon/main.lua) times a practice run. Hold R1 with L1 released, tap R3 to start and tap R3 again while holding R1 to finish. The prompt changes on each action. The start message stays in front of the result even during a short run. These buttons also reach the game. Choose a safe place on foot and check other shortcuts before testing. Beacon requests `input.read` for the buttons.

Declare both `hud.notify` and `graphics.draw` in [manifest.json](../../examples/beacon/manifest.json) for all three calls. Check `SDK.supports` and `SDK.has` before use. From a tick callback, submit an action once, handle an immediate error and keep the returned task. Check `Task.status` on a later tick and use `Task.result` when the task finishes. A successful submission alone does not confirm the action.

| Call | Successful result | Limits per running mod |
| --- | --- | --- |
| `HUD.notify(message, tone, durationMs)` | `true` when queued | 160 Unicode code points. Use `info` (default), `success` or `warning`. Duration 1,000–8,000 ms, default 3,000. |
| `HUD.prompt(message)` | A lease for the prompt | 96 code points. A second active or pending prompt causes `CONFLICT`. |
| `HUD.updatePrompt(lease, message)` | `true` after the text changes | 96 code points. Up to four edits in a rolling second. |

Use plain, visible UTF-8. Avoid empty or whitespace-only strings, control characters, line breaks, directional overrides, `~`, `<` and `>`. The renderer wraps text at up to 42 cells and 79 bytes per line. A particular font may lack glyphs.

Up to three notices can wait or display together in the queue. Only the first displays. Each starts its timer on its first eligible draw. A large time jump expires only the current item. The rolling limit is three successful additions in ten seconds. Pending requests reserve capacity. Handle `LIMIT` for the rate cap and `BUSY` for a still-full queue. Do not retry on every tick.

Release the prompt with `Lease.release` when finished. An expired handle can fail with `STALE_HANDLE` and a different active lease with `NOT_OWNED`. Suspension, stop or loss of either permission clears the prompt and messages. Suspension preserves recent rate charges. Recheck availability after a resume. Treat `DENIED` as a reason to stop requesting the feature.

## Share the screen

Set the optional manifest field `"noticeAnchor": "top-right"` to move the stack. Choose `top-left`, `top-center`, `top-right`, `bottom-left`, `bottom-center` (default) or `bottom-right`. Positions are manual. Other packages can choose the same position. Allow room for the game HUD and preview your combination with [sessions](session.md).

The prompt and notice use ordinary Canvas commands at layer 127, submitted before custom draw callbacks. They show the package ID, abbreviated for long IDs. A one-line prompt uses six commands, a one-line timed message eight. Reserve 14 for both and one extra per additional line. All mods share 72 commands. An over-budget list can be skipped entirely. A successful task cannot guarantee that a frame was visible. The renderer waits for a safe area of at least 360 × 320.

## Check the example

```sh
python3 tools/sdk.py inspect examples/beacon --profile notices-v1
python3 tools/sdk.py context --profile notices-v1 --package examples/beacon --operation HUD.notify --operation HUD.prompt --operation HUD.updatePrompt
```

Read the example and its dependencies first. The following simulation executes trusted code with your account privileges. Select `notices-v1` explicitly to render cards. The unrestricted simulator only models HUD effects.

```sh
python3 tools/simulate.py examples/beacon --profile notices-v1 --trusted --interpreter lua5.4 --fixture fixtures/beacon.json --out build/beacon.json
python3 tools/render.py build/beacon.json --frame 8 --out build/beacon.svg
```

The [fixture](../../fixtures/beacon.json) starts at 100 ms and finishes at 750 ms. Frame 8 shows `Finished in 0.65 seconds`. Frame 9 keeps just the prompt. Later frames check permission loss and suspension. A held button across resume must not start another run.
