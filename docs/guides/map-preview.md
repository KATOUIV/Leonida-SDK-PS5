# Preview map markers

Use the full offline simulator to inspect a mod's map markers separately from its HUD. The preview uses a synthetic grid in metres. No game assets or network access are required. [Map v1](map.md) also supports this example. Its host has stricter style and tracking limits. This test cannot establish in-game compatibility.

## Try Field Notes

Inspect [the manifest](../../examples/fieldnotes/manifest.json), [the Lua entry](../../examples/fieldnotes/main.lua) and [the fixture](../../fixtures/fieldnotes.json). From the SDK root you can start with a static check.

```sh
python3 tools/sdk.py inspect examples/fieldnotes
python3 tools/sdk.py show Blip.track
```

**The simulator has no sandbox.** Review the entire package, its local modules and the [runtime](../../runtime/) yourself before executing it. Use a trusted Lua 5.4 interpreter. Substitute its path for `lua5.4`. Keep output files outside the example package.

```sh
python3 tools/simulate.py examples/fieldnotes --trusted --interpreter lua5.4 --fixture fixtures/fieldnotes.json --out fieldnotes.json
python3 tools/map_preview.py fieldnotes.json --frame 5 --out fieldnotes.svg
python3 tools/map_preview.py fieldnotes.json --frame 8 --out cleared.svg
```

Open the two SVGs locally. Frame 5 contains the player, a waypoint, a green star at camp and the blue car. Frame 8 retains the player and waypoint. Rendering the saved JSON runs no package code.

Hold **L1 + L2** and release **R1** for each tap. Field Notes ignores the opening shortcut of Dial even before focus takes effect. Inputs are shared with gameplay. This example does not reserve focus. See the [shared shortcut test](session.md#check-shortcuts).

| Frame | Input before the frame | Expected result |
|---|---|---|
| 0 | Neutral | The player and waypoint are visible. |
| 1 | Square | A scouting flag appears at the captured position (−260, −120). |
| 2 | Square again | The same flag moves to (80, −140). |
| 3 | Cross | The marker becomes a base camp star and keeps its ID. |
| 4 | Triangle in the car | The car receives its own marker at (140, 90). |
| 5 | Vehicle moves | The car reaches (−210, 70) while the player is on foot at (−80, 140). |
| 6 | Circle | Both leases end. The player's waypoint remains at (360, 180). |
| 7 | Square | A new flag appears with a new ID. |
| 8 | Withdraw `blip.write` | The flag disappears without another button press. |

## Read a trace

For a package declaring `blip.write`, each `draw` step records `frames[i].map`. Add draw steps even if the package has no HUD. `commands` can remain empty. A task may need another tick to commit before the draw step. Check `events` for faults and failed tasks.

- `player` and `waypoint` are optional synthetic positions. They give the person inspecting the fixture context. The trace never grants a script access to a missing permission.
- `blips` contains active markers in creation order. Each has a generation-local `id`, `position`, `tracked` flag and `style`. IDs are diagnostic numbers. A mod must retain the actual lease to update a marker.
- All frames share one XY scale. Positive Y points up. Z is shown in the legend. Symbols approximate the style. `NEAR` indicates the `nearbyOnly` preference. The preview shows all active leases without imposing a visibility radius. Coincident symbols can overlap. Use the legend and trace to inspect them.
- `Blip.place` and `Blip.track` reserve one of 24 slots per mod at acceptance. A 25th request returns `nil, err` with code `LIMIT`. Cancellation frees a reservation. Releasing a marker lets you submit a replacement in the same tick.
- A tracked marker follows its entity. A manual move fails with `UNSUPPORTED`. Losing the entity ends its marker. Releasing a marker does not change a waypoint.
- The [runtime tests](../../tests/runtime/blips.lua) exercise two instances sharing ownership records. Foreign active leases return `NOT_OWNED`. Unknown handles return `STALE_HANDLE`. The tests also cover control characters in labels, cancellation, timeout, permission withdrawal, suspension and restart.

The renderer rejects unknown symbols, duplicate IDs, out-of-range values and more than 24 markers in a frame. It treats markup in labels as plain text. Review traces before sharing them because they can include positions, logs and settings.
