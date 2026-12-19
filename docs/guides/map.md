# Map v1

Choose a specific symbol with the optional `sprite` field. [Find a sprite and see an example](symbols.md#choose-a-map-sprite).

**Experimental, story mode only.** This target extends [Settings v1](settings.md) with five operations. The 77 names describe a development host. Game verification is pending. See [the profile](../../spec/map-v1.json), [the operation list](../../llms-map.txt) and [Field Notes](../../examples/fieldnotes/main.lua).

Use `L.Lease.release(marker, "Blip")` to remove a marker you own. The optional module check also works with `L.Lease.active(marker, "Blip")`. A valid lease from another module gives `INVALID_ARGUMENT` and stays unchanged. See [marker ownership](directory.md#marker-ownership).

## Try a package

Use static checks first. Input and player or vehicle reads require their own permissions. The `blip.write` grant enables the four marker operations. A mod that places only known coordinates can omit input and player access.

```sh
python3 tools/sdk.py inspect examples/fieldnotes --profile map-v1
python3 tools/sdk.py check examples/fieldnotes --profile map-v1
```

The simulator has **no sandbox**. Review all package sources, modules and the [runtime](../../runtime/) yourself. After review, use a trusted Lua 5.4 interpreter. Run from the SDK root and keep outputs outside the package.

```sh
python3 tools/simulate.py examples/fieldnotes --profile map-v1 --trusted --interpreter lua5.4 --fixture fixtures/fieldnotes.json --out trip.json
python3 tools/map_preview.py trip.json --frame 5 --out trip.svg
```

Follow [the map walkthrough](map-preview.md) for all nine frames. The simulator uses portable symbols. The host can substitute a vehicle, a dot or a friendly marker. Color and the label help distinguish camps, flags and other locations sharing a symbol. Actual sprite resolution, placement and timing need in-game checks.

## Lifetime and limits

- Submit `Blip.place` with coordinates and a style. Await a successful `Task.result` before saving its lease. `Blip.move` updates a fixed marker. `Blip.restyle` accepts a complete replacement style. Submit one edit per marker at a time. An overlapping edit can return `BUSY`.
- For `Blip.track`, use `Player.vehicle` then `Vehicle.entity` while seated. This target only accepts the current vehicle at submission. The marker can follow the same vehicle after exit while it remains available. A reused vehicle slot cannot inherit it. Check `Lease.active` before an edit. Moving a tracked marker manually fails with `UNSUPPORTED`.
- Use opaque RGB colors with alpha 255, scale 0.5 to 2, and 1 to 48 printable ASCII characters excluding `~`, `<` and `>`. Omit `nearbyOnly` or set it to false. Unsupported styles fail without changing the existing marker.
- Up to 24 active or reserved markers per package and 48 across packages. The first excess submission returns `LIMIT`. The simulator models one package per invocation. It cannot certify shared capacity. Game resources can run out earlier.
- Keep a task until a terminal result, consume the result once, cancel pending work on stop and call `Lease.release` when finished. An interrupted or stopped generation loses its markers. Actions and their results can span multiple ticks. A map-only package can keep existing pins while the pause map is open. Packages with gameplay actions may suspend and lose leases. Recheck them when play resumes.
- Marker leases never grant control of the player's waypoint. Use `World.waypoint` separately if you need to read it.
