# Preview several panels together

Combine selected frames from up to 16 [Canvas v2](canvas-v2.md), [Canvas v3](canvas-v3.md), [Canvas v4](canvas-v4.md), [Settings v1](settings.md), [Map v1](map.md), [Motion v1](motion.md), [Status v1](status.md), [Controls v1](controls.md), [Analog v1](analog.md), [Canvas v5](canvas-v5.md), [Rider v1](rider.md), [Canvas v6](canvas-v6.md), [Pursuit v1](pursuit.md), [Clock v1](clock.md) or [Notices v1](notices.md) mods in one SVG. The compositor reads saved JSON traces, checks their drawing commands and reports how the panels share a **72-command frame budget**. It runs offline with Python 3.10+ and the standard library. It does not execute mod code.

For controller conflicts and focus loss after a skipped panel, run a [shared input session](session.md).

Run commands from the SDK root. If you already have traces from these profiles, skip directly to [combining frames](#combine-frames).

## Record the two examples

**Simulation executes code with your operating system privileges.** Before running either example, personally review the [stopwatch](../../examples/stopwatch/main.luau), its [panel module](../../examples/stopwatch/scripts/panel.luau), the [speedometer](../../examples/speedometer/main.luau), both packages and the [runtime](../../runtime/). Use a trusted local Luau interpreter. There is no sandbox. Only pass `--trusted` after that review. Use static checks alone for unfamiliar packages.

This preflight reads the source without running it.

```sh
python3 tools/sdk.py check --profile canvas-v2 examples/stopwatch examples/speedometer
```

Record one trace per reviewed package with the same profile. Replace `luau` with the path to your interpreter if needed. Keep both output files outside the package directories.

```sh
python3 tools/simulate.py examples/stopwatch --profile canvas-v2 --trusted --interpreter luau --fixture fixtures/stopwatch.json --out watch.json
python3 tools/simulate.py examples/speedometer --profile canvas-v2 --trusted --interpreter luau --fixture fixtures/speedometer.json --out speed.json
```

Check for script faults before using the results. The [simulator guide](simulator.md) explains the event log and exit codes.

## Combine frames

```sh
python3 tools/compose.py --panel Watch.luau watch.json 1 --panel Speed.luau speed.json 0 --out preview.svg
```

Open `preview.svg` locally. The JSON report appears on standard output. Each `--panel` selects one frame using three arguments in order.

| Argument | Example | Meaning |
|---|---|---|
| Name | `Watch.luau` | Target script filename, including extension. Use a distinct ASCII filename of at most 63 bytes. This name controls ordering. |
| Trace | `watch.json` | Saved output from `tools/simulate.py --profile canvas-v2`. |
| Index | `1` | Zero-based frame index in that trace. Index 1 selects the second frame. |

Use ASCII letters, digits, underscores, hyphens, spaces and periods in the filename. A space or period cannot come first. Quote names containing spaces. Match the extension to the trace language (`.lua` or `.luau`). Names must be unique even when compared without regard to case. The trace must identify its profile as `canvas-v2`, `canvas-v3`, `canvas-v4`, `settings-v1`, `map-v1`, `motion-v1`, `status-v1`, `controls-v1`, `analog-v1`, `canvas-v5`, `rider-v1`, `canvas-v6`, `pursuit-v1`, `clock-v1` or `notices-v1`. If an older trace lacks that field, record it again with the current simulator and the matching profile. The report lists each panel’s profile and uses `mixed` for a combination.

If you already recorded [Pulse](simulator.md#run-the-examples) with `--profile status-v1`, combine its first loss indicator with the saved speedometer. The same shared drawing budget applies to both profiles.

```sh
python3 tools/compose.py --panel Pulse.luau pulse.json 1 --panel Speed.luau speed.json 0 --out status-preview.svg
```

Use 16:9 frames. The supplied [stopwatch fixture](../../fixtures/stopwatch.json) records 1920 × 1080 frames. The [speedometer fixture](../../fixtures/speedometer.json) records 1280 × 720 frames. Both use the same 1920 × 1080 logical drawing coordinates. Frame indices and timestamps are independent. You choose the moments to compare.

| Expected drawing order | Selected frame | Visible content | Commands |
|---|---:|---|---:|
| `Speed.luau` | 0 | Lower right, `036 km/h` | 3 |
| `Watch.luau` | 1 | Upper right, `00:01:23.45` | 24 |

Both panels should fit without overlap. Together they consume 27 commands and leave 45 available.

## Understand ordering and omissions

1. Panels are considered in ascending ASCII filename order. Here `Speed.luau` precedes `Watch.luau` even though the watch is listed first on the command line.
2. Within each panel, commands follow local layer and submission order. A layer change cannot move a command across another mod's panel.
3. Commands whose effective alpha rounds to zero are discarded before counting. Gradients and outlines already appear as several rectangles in a Canvas trace.
4. A panel must fit in the remaining budget in full. An oversized panel is skipped. Its commands consume no slots, and the next panel can still fit. For example, with 10 slots left, a 24-command panel is skipped and a subsequent three-command panel leaves seven slots.

## Read the report

Canvas v3 and its extensions expand text and paths into individual commands before composition. Canvas v4, Status v1, Controls v1, Analog v1, Canvas v5 and Rider v1 apply clipping before export. Commands discarded by the clip still count against the mod’s own budget, but only exported commands reach the compositor. Add frame 2 of [Route Card](canvas-v3.md#preview-the-route-card) to the supplied pair for a total of 46 commands.

Check `profile`, `limit`, `used` and `remaining` for the combined frame. The `panels` array lists each `file` and selected `frame`. Compare `submitted` (commands in the trace) with `requested` (commands left after removing transparent draws). The `status` field explains what reached the SVG.

| Status | Effect on the budget |
|---|---|
| `shown` | The panel used all `requested` slots. |
| `empty` | The panel requested zero slots. Check the selected frame. The speedometer intentionally draws nothing on frames 2 and 3. |
| `skipped` | The panel requested more slots than remained. Reduce its draw count or the cost of earlier panels. |

Each entry in `overlaps` identifies a pair of `files` and the number of detected `intersections`. An empty array means no possible overlap was detected among the displayed panels.

## Check every draw

Use the word `all` in place of each frame index to scan a whole recording. Use the same fixture for each panel. Draw counts and timestamps must match exactly. Two draws at the same time are paired in recording order. Different resolutions are fine at 16:9. All traces together must fit in 32 MiB. Record fresh traces if the tool reports missing HUD counters. Existing traces still work for single-frame previews.

The [shared scenario](../../fixtures/shared-hud.json) combines health loss, animation, driving, a waypoint, lap times and suspension. Before executing this example, read the [trust rules](simulator.md), review the [runtime](../../runtime/), all six [packages and their modules](../../examples/) and the interpreters. Run from the SDK root with the CLI names adjusted to your installation.

```sh
mkdir -p build/shared-hud
for name in pulse clipmeter splitboard stopwatch routecard speedometer; do
    case "$name" in
        splitboard|routecard) cli=lua5.4 ;;
        *) cli=luau ;;
    esac
    python3 tools/simulate.py "examples/$name" --profile status-v1 --trusted \
        --interpreter "$cli" --fixture fixtures/shared-hud.json \
        --out "build/shared-hud/$name.json" || exit 1
done
python3 tools/compose.py \
    --panel 01-Pulse.luau build/shared-hud/pulse.json all \
    --panel 02-ClipMeter.luau build/shared-hud/clipmeter.json all \
    --panel 03-SplitBoard.lua build/shared-hud/splitboard.json all \
    --panel 04-Stopwatch.luau build/shared-hud/stopwatch.json all \
    --panel 05-RouteCard.lua build/shared-hud/routecard.json all \
    --panel 06-Speedometer.luau build/shared-hud/speedometer.json all \
    --out build/shared-hud/preview.svg > build/shared-hud/shared.json
```

The SVG shows the first frame with the most requested slots. The JSON contains every frame and a summary by filename. In this example `peakRequested` is 104 on frame 9 and `peakUsed` is 72 on frames 4 and 7. A difference of 32 means 32 fewer requests would let every submitted panel fit in the busiest frame. Entire panels can be larger than the excess.

| Frame | Requested | Shown | What to check |
|---|---:|---:|---|
| 4 | 91 | 72 | Route Card needs 19 slots. The later speedometer fits the three remaining slots. |
| 5 | 94 | 71 | Pulse shows damage. Route Card and the speedometer are skipped. |
| 6 | 0 | 0 | Suspension clears the display. |
| 7 | 92 | 72 | The speedometer returns at 108 km/h. |
| 8 | 65 | 65 | Every nonempty panel fits. |
| 9 | 104 | 65 | Stopwatch and Route Card are skipped. |

Use `panels[filename].skippedFrames` to locate competition for the shared list. Use `localLimitFrames` to find display list failures inside a single mod. These failures can occur even when the shared display has free slots. Check [frame counters](simulator.md#draw-counters) for the first refused call. Exported commands hidden by alpha rounding contribute to `submitted` and consume no shared slots. Use the same numeric index for every panel to inspect another frame as an SVG.

## Check a group of mods

With `all`, inspect `resources` before drawing conclusions from the busiest frame.

- `scripts` counts the supplied traces and `scriptLimit` is the maximum group size. The six examples above have a combined ceiling of 96 MiB in `sumVmLimitsBytes`. The interpreter memory actually used remains unknown, so `vmUsedBytes` is null. Use [the inspector](inspect.md) for individual file sizes.
- `stepsMatch` compares the recorded SHA-256 digests of the fixture steps. False means that even with identical draw times the scenarios differ. Null means at least one digest is missing and no mismatch was established. See `missingStepsHashes` for older traces. A match excludes initial grants and storage and cannot verify authenticity or interactions between mods.
- `repeatedIds` lists files claiming the same package ID. Review these for duplicated tests and settings conflicts. The report still shows each file separately. These diagnostics leave the existing strict drawing checks unchanged.

For each file, `peakCulled` counts the most commands the local renderer culled in a frame. `peakAlphaHidden` covers exported commands whose alpha rounded to zero. `peakRequested` measures peak shared demand. `peakAdmitted` measures the most commands actually included for that panel. Individual peaks can occur in different frames. Use the top-level `peakRequested` for simultaneous demand.

## Check overlap in a script

Add `--strict` to flag omitted panels and possible overlap. Redirect standard output to save the JSON report separately from the SVG.

```sh
python3 tools/compose.py --panel Watch.luau watch.json 1 --panel Speed.luau speed.json 0 --out preview.svg --strict > report.json
```

With valid inputs, strict mode writes the SVG and report before returning **exit code 3** for a skipped panel, possible overlap or a recorded local display list refusal in any selected frame. The two supplied frames should pass. The six-panel scenario intentionally triggers code 3 in strict mode. Review the report and open the SVG before moving a panel.

Overlap detection compares axis-aligned bounding boxes of text, rectangles and individual path batches from different displayed mods. Path boxes include stroke width. Empty space inside a curved path can cause an overlap warning. It ignores shapes within the same panel and panels omitted by the budget. A rectangle behind its own label is normal. Rounded corners, glyph shapes and approximate text widths can make a reported intersection look harmless. Overlap alone does not remove a panel.

The [SVG renderer](runtime-graphics.md) checks drawing data and produces an offline preview. A combined image tests one arrangement of saved frames. It cannot verify simultaneous input, resource use, frame timing or behaviour in the game.

## Symbols and PNGs

For a saved trace, add `--assets Atlas.lua samples/atlas-game` to embed the PNGs from that package. Supply the catalog filename used in `--panel` and the package root. The tool checks the decoded pixels against the trace inventory. No path in the trace selects a package. Omit the option for labeled image boxes.

Current texture traces support shared limits even with image boxes. Old traces without an inventory set `sharedTextureLimitsChecked` to false. Regenerate those traces before relying on the result.

Each visible button, static blip or image uses one command. Desktop previews use vector controller icons and text labels for map symbols. A frame allows 72 commands, four textures and 4096 source pixels across the mods. Identical pixel data with equal dimensions counts once within a mod and separately across mods. When a panel exceeds a limit the tool skips the entire panel and records `skippedBy` as `commands`, `textures` or `pixels`. Later panels can use the remaining space.
