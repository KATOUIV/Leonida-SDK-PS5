# Canvas v1 developer profile

**Experimental profile · public beta 0.1.0 · PS5 story mode.** Canvas v1 adds six operations and support for package-local source modules to [Story v1](story.md). The [Canvas declaration](../../spec/canvas-v1.json) contains 65 names and the same ten permissions as Story. A declaration gives no guarantee of live behaviour.

## Package layout

Keep one `manifest.json` and **at most eight source files**, including the entry. Choose `main.lua` for Lua 5.4 or `main.luau` for Luau. Place up to seven more files under `scripts/` using the entry's extension. Unused sources count toward the limit. The manifest does not. Do not include an `assets/` directory.

Import the SDK with `local L = require("@leonida/sdk")`. For example, an entry can load `scripts/ui/panel.luau` with `require("./scripts/ui/panel")`. That module can load its sibling `scripts/ui/colors.luau` with `require("./colors")`. Import during startup. Use forward slashes and exact case, omit extensions and avoid parent traversal. Each module returns one value, often a table. Subsequent imports in the same generation reuse that value. A reload clears the module cache. See the [package rules](../design/packages.md#source-and-dependencies).

## Drawing and command costs

Use `graphics.draw` for drawing during `onDraw`. All draw handlers in one mod share a budget of **48 commands per frame**. A compound operation consumes the number of commands shown below. Inspect `L.Graphics.usage().commands` when deciding whether optional content fits.

| Operation | Behaviour | Commands |
|---|---|---:|
| `Color.hex(value)` | Parse `#RRGGBB` or `#RRGGBBAA`, case insensitive. No permission required. | 0 |
| `Draw.translate(offset)` | Move subsequent content by a local Vec2 offset in points. | 0 |
| `Draw.scale(factor, pivot?)` | Apply a uniform scale about the local origin or a supplied pivot. Keep cumulative scale within 1/64 through 64. | 0 |
| `Draw.outline(rect, color, width?, radius?)` | Draw a square inside border. Omit the radius or pass 0. The width defaults to 1 and must be positive, up to half the shorter side. | 4, or 2 if the top and bottom bands meet |
| `Draw.gradient(rect, first, last, axis?)` | Fill with eight color bands. The default `vertical` axis runs from top to bottom. Use `horizontal` for left to right. | 8 |
| `Draw.line(a, b, color, width?)` | Connect two points sharing X or Y. Use positive width, default 1. Diagonal lines are unsupported. | 1 |

A gradient, a regular outline, a horizontal divider and one text label use 14 commands. Three such panels leave six commands for the frame. A fourth complete panel would exceed the limit. Translation and scale affect later drawing. Use `Draw.push()` and `Draw.pop()` to restore the transform, opacity and layer. The stack holds 16 saved states per callback.

The simulator records outlines, lines and gradient bands as filled rectangles. If a compound operation would exceed the command budget, it returns `LIMIT` without submitting a partial shape. Diagonal lines and rounded outlines with an otherwise valid nonzero radius return `UNSUPPORTED`.

Use reference points on a canvas 1080 points high. Anchor important content inside `Graphics.safeArea()`. Keep transformed positions within ±16,384 points on both axes and transformed shapes within 3840 × 2160 points. Each text command accepts one literal UTF-8 line of at most 79 bytes. Supply only `size` in the style. Keep text size between 4 and 256 points both before and after scaling. Custom fonts, texture assets, arbitrary rotations and clipping are outside this profile.

## Story behaviour

All Story operations remain available. Request only the permissions your mod uses. Read controller edges and submit changes during tick. Controller input stays available to gameplay. Check immediate errors, poll tasks on later ticks and consume each terminal result once. Release leases when the effect ends and clean up outstanding work in `Events.onStop`.

* Call `Player.heal()` without a points value. Only a full heal is supported.
* Repair only the vehicle currently driven by the local player. Acquire a fresh reference with `Player.vehicle()`.
* The Z value in `World.waypoint()` is a zero placeholder. The travel request checks the actual destination in the model.

## Check and preview

Run the following static checks from the SDK root. Direct calls spelled `L.Module.function(...)` are checked in the entry and local sources. The checker cannot resolve every alias, runtime argument, import or command count.

```sh
python3 tools/sdk.py check --profile canvas-v1 examples/stopwatch
python3 tools/sdk.py find --profile canvas-v1 Draw
python3 tools/sdk.py show --profile canvas-v1 Draw.outline
```

**Only execute code you have personally reviewed and trust.** Inspect the [stopwatch package](../../examples/stopwatch/), all its modules, the [runtime](../../runtime/) and the local interpreter first. The desktop simulator has no sandbox. It runs with your system privileges. Use `--trusted` only after review. Keep output files outside the package.

```sh
python3 tools/simulate.py examples/stopwatch --profile canvas-v1 --trusted --interpreter luau --fixture fixtures/stopwatch.json --out stopwatch.json
python3 tools/render.py stopwatch.json --frame 0 --out stopwatch.svg
```

The [entry](../../examples/stopwatch/main.luau) handles time and input. Its [panel module](../../examples/stopwatch/scripts/panel.luau) draws the display. Hold L1 and R1, then press D-pad Right to start, pause or resume. D-pad Down resets the watch while both shoulder buttons are held.

Inspect the trace for 65 names in `supported` and check `events` for faults. The [fixture](../../fixtures/stopwatch.json) produces six frames of 24 commands each. Change the zero-based frame number to compare the results.

| Frame | State | Expected display |
|---|---|---|
| 0 | Ready | `00:00:00.00` |
| 1 | Running | `00:01:23.45` |
| 2 and 3 | Paused for two seconds | `00:01:23.60` in both frames |
| 4 | Resumed | `00:01:25.00` |
| 5 | Reset | `00:00:00.00` |

The [simulator guide](simulator.md) covers fixture syntax. The [graphics guide](runtime-graphics.md) covers SVG previews. Omitting `--profile` selects the full simulator API, whose available operations, drawing behaviour and quotas differ.
