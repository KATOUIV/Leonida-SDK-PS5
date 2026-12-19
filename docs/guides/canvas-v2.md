# Canvas v2 developer profile

**Experimental profile · public beta 0.1.0 · PS5 story mode.** [Canvas v2](../../spec/canvas-v2.json) keeps all 65 operations and ten permissions from [Canvas v1](canvas.md). It allows 32 source files and 72 drawing commands per frame. A simulator result describes the supplied test inputs only.

## Package and memory budgets

| Resource | Canvas v2 limit | What counts |
|---|---:|---|
| Source files | 32 | One entry and up to 31 local modules under `scripts/`, including unused sources. The manifest is separate. |
| Individual source file | 128 KiB | UTF-8 bytes before packaging. |
| Combined source files | 1 MiB | All input sources, as in the [public package contract](../design/packages.md). |
| Finished package | 1 MiB | The entire assembled package, including the runtime and packaging overhead. |
| Script memory | 16 MiB | Maximum per active script in the game development target. |
| Active scripts | 16 | Simultaneously active scripts in the game development target. |
| Packaged assets | 0 | Omit `assets/`. No custom texture or font files. |

Keep `manifest.json` and exactly one `main.lua` or `main.luau` at the package root. Use the same language in every module. During startup, import the SDK with `local L = require("@leonida/sdk")`. Use `require("./scripts/panel")` for a local panel and omit the extension. Resolve nested paths relative to their importing file. Each local module must return a value. Imports are cached until reload.

**Leave room for the runtime.** The source limit and the finished-package limit are separate checks. For example, 900 KiB of input leaves only 124 KiB for the runtime and all remaining bytes in a 1 MiB package. Check the actual finished size after assembly. Passing static preflight proves neither that the final package fits nor that execution stays within the memory budget. The desktop simulator runs one package at a time and does not enforce the game host's memory or concurrency limits.

## Drawing budget

The game development target shares **72 commands per frame across all active scripts**. The simulator instead allows **72 commands per mod per frame**. All draw callbacks of that mod use the same counter. `L.Graphics.usage()` reports this mod's usage. It cannot reserve room in a shared game frame. If three overlays each emit 24 commands, they consume the entire shared budget.

| Drawing operation | Commands | Constraints |
|---|---:|---|
| Rectangle | 1 | Rounded fills are supported. |
| Text | 1 | One literal UTF-8 line of at most 79 bytes. Supply only `size` in the style. |
| Line | 1 | Horizontal or vertical, with a positive width. |
| Outline | 4 or 2 | Square corners only. Omit radius or pass zero. Two bands suffice if the top and bottom meet. |
| Gradient | 8 | Eight color bands. Default vertical, with horizontal also supported. |
| Layer, opacity, translation, scale, push and pop | 0 | Save up to 16 states per callback. Cumulative scale stays in 1/64 through 64. |

Use `graphics.draw` for drawing during `onDraw`. The reference height is 1080 points. Anchor important information inside `Graphics.safeArea()`. Keep transformed positions within ±16,384 points, transformed shapes within 3840 × 2160 points and text between 4 and 256 points both before and after scaling. A compound operation that exceeds the simulator budget returns `LIMIT` without submitting a partial shape. Diagonal lines and rounded outlines with an otherwise valid nonzero radius return `UNSUPPORTED`.

## Story behaviour

The [Story restrictions](story.md) still apply. Read inputs and submit gameplay requests in tick. A controller press can also affect the game. Handle immediate errors first. Poll accepted tasks on later ticks, consume each terminal result once and release leases when their effects end. Use `Events.onStop` to clean up pending work.

* Call `Player.heal()` without an explicit amount. Only a full heal is supported.
* Acquire a fresh reference with `Player.vehicle()`. A repair is available only to the local driver.
* The Z value in `World.waypoint()` is zero and gives no information about ground height.

## Check and preview

Run static checks from the SDK root. They inspect the manifest, file tree, permissions and direct calls throughout the entry and local modules. They cannot resolve every alias, runtime argument or import.

```sh
python3 tools/sdk.py check --profile canvas-v2 examples/stopwatch
python3 tools/sdk.py find --profile canvas-v2 Draw
python3 tools/sdk.py show --profile canvas-v2 Graphics.usage
```

**Only execute code you have personally reviewed and trust.** Inspect the [stopwatch package](../../examples/stopwatch/), all its modules, the [runtime](../../runtime/) and the local interpreter first. The desktop simulator has no sandbox and runs with your system privileges. Use `--trusted` only after review. Keep output files outside the package.

```sh
python3 tools/simulate.py examples/stopwatch --profile canvas-v2 --trusted --interpreter luau --fixture fixtures/stopwatch.json --out stopwatch-v2.json
python3 tools/render.py stopwatch-v2.json --frame 1 --out stopwatch-v2.svg
```

For the supplied [fixture](../../fixtures/stopwatch.json), expect 65 registered names and six frames with 24 commands each. Frame 1 shows a running stopwatch at `00:01:23.45`. Check the event log for faults. This example also fits Canvas v1. A package that uses more than eight source files or 48 draw commands requires the newer profile to use those larger budgets. See [the simulator guide](simulator.md) and [the SVG preview guide](runtime-graphics.md).
