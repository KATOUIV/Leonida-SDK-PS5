# Canvas v3 developer profile

**Experimental profile · public beta 0.1.0 · PS5 story mode.** [Canvas v3](../../spec/canvas-v3.json) keeps all 65 [Canvas v2](canvas-v2.md) operations and adds three, for **68 operations**. Use it to measure labels, draw multiple lines of text, fill circles and connect points with horizontal and vertical strokes. You supply the panel layout and interaction. This profile makes no guarantee of live support or exact font metrics.

## Check a package without running it

From the SDK root, use Python 3.10+ and the standard library. The [stopwatch](../../examples/stopwatch/) uses the shared Canvas v2 subset, so it should also pass a Canvas v3 check.

```sh
python3 tools/sdk.py check --profile canvas-v3 examples/stopwatch
python3 tools/sdk.py show --profile canvas-v3 Font.measure
python3 tools/sdk.py show --profile canvas-v3 Draw.circle
python3 tools/sdk.py show --profile canvas-v3 Draw.polyline
```

Replace `examples/stopwatch` with your package directory to check your own mod. Static preflight checks the package tree, manifest, permissions and direct SDK calls. It cannot predict the text or point coordinates a script will produce. Keep unfamiliar packages on this static path.

## Preview the Route Card

[Route Card](../../examples/routecard/main.lua) tracks horizontal straight-line distance from the player to a map marker. Changing the marker resets the initial distance. The stepped path shows progress since the marker was chosen. It does not show the road layout.

Review the example, [fixture](../../fixtures/routecard.json), [runtime](../../runtime/) and tools first. The simulator executes trusted source with your operating system privileges and has no sandbox. Only run the following simulation after review with a trusted local Lua 5.4 interpreter.

```sh
python3 tools/sdk.py check --profile canvas-v3 examples/routecard
python3 tools/simulate.py examples/routecard --profile canvas-v3 --trusted --interpreter lua5.4 --fixture fixtures/routecard.json --out trip.json
python3 tools/render.py trip.json --frame 2 --out trip.svg
```

Actual fonts can be narrower than the preview. Leave room around badges, keep labels short and check readability at the intended display size. Check for faults in the events. Frame 2 shows 500 m and 60% CLOSER with 19 commands. Frame 3 shows START at a different marker also 500 m away. Frame 5 shows AT PIN. Frames 0 and 6 have no marker. Use the [profile reference](../../llms-canvas-v3.txt) for AI-assisted authoring.

## Count the commands

The same ten permissions as Canvas v2 are available. All four calls below use `graphics.draw`. Request it in the manifest and check the second return value for errors.

| Call | Phase | Cost |
|---|---|---|
| `L.Font.measure(text, style)` | Tick or draw | One measurement, zero draw commands |
| `L.Draw.text(text, position, color, style)` | Draw | One command per nonempty output line |
| `L.Draw.circle(center, radius, color)` | Draw | One filled rounded square |
| `L.Draw.polyline(points, color, width, closed)` | Draw | One rectangle per segment |

The simulator allows **72 commands per mod per frame**. The development target shares **72 across all active scripts**. A single mod's `L.Graphics.usage()` cannot tell you what another mod will submit. The [Canvas v2 package and memory limits](canvas-v2.md#package-and-memory-budgets) still apply. Allow up to 32 sources of 128 KiB each, 1 MiB of sources in total and 1 MiB for the finished package including the runtime. No assets are supported. The target allows up to 16 active scripts with 16 MiB per script.

## Measure and draw the same text

Pass the same literal UTF-8 string and style to both calls. `Font.measure` reports local dimensions **before drawing transforms**. It returns `width`, `height`, `baseline`, `lines`, `glyphs` and `truncated`. The width is the widest retained line. Height includes blank lines. Check `truncated` when showing information that must remain visible. Each tick pass and each draw pass has its own limit of **64 measurements**.

Both calls use the built-in face. Omit `font`. These are the six available style fields.

| Field | Default | Meaning |
|---|---|---|
| `size` | 24 | Text size in local points, from 4 to 256. |
| `align` | `"left"` | Align the left edge, center or right edge of each line to `position.x` with `"left"`, `"center"` or `"right"`. The first line starts at `position.y`. |
| `maxWidth` | Unlimited | Positive width in local points. Without a width limit, only explicit line breaks start a new line. |
| `overflow` | `"clip"` | Keep whole cells that fit with `"clip"`, fit a trailing marker with `"ellipsis"` or continue on another line with `"wrap"`. |
| `maxLines` | 8 | Keep at most this many lines, from 1 to 8. |
| `lineHeight` | `1.25 * size` | Vertical space per line in points, from `size` to `4 * size`. |

**Width and byte limits are separate.** A cell is approximately `0.6 * size` points wide. At size 20, a 65-point column fits five whole cells. Clipping `"123456"` there retains `"12345"`. Multi-byte characters may fill the byte budget well before a column looks full.

* Each input can contain up to **512 UTF-8 bytes**, including line breaks.
* Each resulting line can contain up to **79 UTF-8 bytes**, including any ellipsis. A longer line returns `LIMIT`. For example, 40 copies of `é` (U+00E9) occupy 80 bytes. Without wrapping or clipping, that single line exceeds the limit.
* An explicit blank line adds height and uses one of the eight lines. It emits no draw command.

For example, measure `"LAP 2\n\nREADY"` at size 20 with a line height of 25. Expect three lines, a height of 75 points and an approximate width of 60 points. Drawing it costs **two commands**. Scaling the drawing changes its displayed size while the measurement stays in local points.

## Draw a marker and a path

A filled circle of positive radius `r` uses a square of side `2 * r` centered on the supplied point. Its four corners have radius `r`. A marker centered at `{x=100, y=80}` with radius 6 occupies a 12 × 12 square starting at `{x=94, y=74}`.

For a polyline, pass an ordered array of 2 to 256 points with a positive stroke width. A closed path needs at least three points. Each consecutive pair must differ on **exactly one axis**. Diagonal and zero-length segments return `INVALID_ARGUMENT`. The default width is one point. The path is open unless you pass `true` for `closed`, which adds the segment from the last point back to the first. Apply the same axis and length rules to this segment. Leave out a repeated starting point when closing a path.

| Points in order | Open | Closed |
|---|---|---|
| (100, 80), (160, 80), (160, 120) | Two commands | Rejected because the closing edge is diagonal |
| (100, 80), (160, 80), (160, 120), (100, 120) | Three commands | Four commands |

A failed polyline submits no segments. If only three command slots remain, the four-edge closed path returns `LIMIT` and leaves all three slots available. With room for the full drawing, the closed path, the marker and the two visible text lines above cost **seven commands** in total.
