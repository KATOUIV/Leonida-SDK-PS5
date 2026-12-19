# Editor and language assistance

The checked-in [LuaLS declarations](../../types/leonida.d.lua) and [Luau module](../../types/leonida.luau) cover the full simulator API. Generate a smaller pair for work on a specific mod. All commands below run from the SDK root. Generation uses Python 3.10+ and the standard library. It does not execute mod code.

## Choose a target

```sh
python3 tools/sdk.py types --profile rider-v1 --out build/rider-all
python3 tools/sdk.py types --profile rider-v1 --package examples/rider --out build/rider-editor
```

The first command exposes all 108 operations in Rider v1. The second keeps 72 operations including baseline helpers, drawing and the permitted player and character reads. Both use the same profile-specific signatures as `sdk.py show --profile rider-v1 Player.heal`. The profile only accepts `Player.heal()`. The Rider example lacks `player.health`, so its filtered declarations omit the operation entirely.

- Select exactly one declaration directory in your workspace. Loading the full API alongside a filtered set can bring unwanted suggestions back.
- Keep generated files outside the package. Choose a new output directory for each generation. Existing folders are never overwritten.
- With `--package`, the package must pass static inspection for this profile. Operations are selected by **all declared permissions**, including ones the mod has yet to use. For example, `Input.focus` requires both `input.focus` and `input.read`. No command grants permissions.
- Generate again after changing the manifest, target profile or SDK. For a new project or a package that fails inspection, omit `--package` to browse all operations in the target profile. Use [inspect](inspect.md) to diagnose failures.

## Lua 5.4

Point your Lua language server's workspace library at the generated directory, for example `build/rider-editor`. Its `leonida.d.lua` declares the SDK module and handle types. If your editor cannot resolve the package name automatically, annotate the import explicitly.

```lua
---@type Leonida.API
local L = require("@leonida/sdk")
```

The empty bodies supply completion metadata. Keep the file off the runtime module path.

## Luau

The generated `leonida.luau` exports `SDK`, module tables and the types used by the selected calls. It returns an empty table if executed. An editor supporting relative Luau type imports can check this scratch file beside the generated Rider module.

```luau
--!strict
local Types = require("./leonida")
return function(L: Types.SDK): number?
    local seat, err = L.Player.seat()
    if err then return nil end
    return seat
end
```

Keep the scratch file outside the package. A real package uses the host import `require("@leonida/sdk")`. The SDK does not ship a language server, editor extension or alias installer. Luau uses number for the portable integer contract. Editor types cannot enforce value ranges, lifecycle, runtime grants or ownership. A shaped table cannot substitute for a host reference.

## Check a Lua 5.4 package

Use the compiler from the Lua 5.4 installation. Supply the executable name or its path. The checker verifies the version and tests that the compiler rejects reassignment of a constant. A Lua 5.5 compiler fails this check because the target language is 5.4.

```sh
python3 tools/typecheck.py examples/rider --profile rider-v1 --luac luac5.4
```

The checker first applies [package inspection](inspect.md), then checks a fresh copy. It runs the compiler with `-p` on each source, including unused modules. This only parses the file. The tool also compares direct `L.Module.method(...)` calls against the selected profile. It performs no type inference for variables or calls through aliases.

| Diagnostic | Example | Resolution |
|---|---|---|
| `SyntaxError` | Missing `end` | Read the compiler message and line. The compiler supplies no column. |
| `PhaseError` | `L.Input.pressed("cross")` inside an inline draw handler | Read input in tick and save the result for draw. |
| `ArityError` | `L.Player.heal(25)` on Rider v1 | Use `L.Player.heal()` where supported. |
| `ArgumentError` | `L.Draw.opacity(50)` in draw | Supply a fraction such as `0.5`. |

The JSON report lists the compiler version, source digests, declared permissions and diagnostics. Check `ok` and the exit code. Preparation failures are in `errors`. Check `file`, `line`, `column`, `kind` and `message` for source errors. A failure in one module does not skip the following modules.

The scanner recognizes the startup phase, direct anonymous event and timer handlers, required arguments, common literal types, plain enum strings, selected numeric limits and simple record fields. It skips uncertain cases, including functions passed by name, computed keys and the number of results from a final unparenthesized call. An explicit trailing nil is valid for an extra return. Use the same `L` import throughout a module without shadowing it. Use simulator tests for computed expressions and actual runtime behaviour.

## Typecheck a Luau package

Use an installed, trusted copy of `luau-analyze` with strict mode, GNU diagnostics and support for `.luaurc` aliases. The workflow was tested locally with Luau 0.748. Pass a path or a command on your PATH. Run the command from the SDK root.

```sh
python3 tools/typecheck.py examples/stopwatch --profile canvas-v1 --analyzer luau-analyze
```

The checker first applies [package inspection](inspect.md), including permissions and imports. It copies the verified sources into a temporary directory, inspects those bytes again and maps `@leonida/sdk` to a generated declaration with a typed return. It checks every source, even unused modules. The original project and editor configuration stay untouched. A deliberately mistyped call to `SDK.version` checks that the analyzer actually sees the API. Only the analyzer runs. No package is executed.

The JSON report includes `ok`, profile, declared permissions, available operation count, source paths and digests. Read `diagnostics` for the file, line, column, end position, kind and message. Locations use the analyzer's one-based coordinates. For a problem before analysis, read `errors`. A failed check exits nonzero. A lint warning alone can accompany `ok: true`. Review the diagnostics before sharing a report, as messages can mention your code.

For example, passing `L.Math.vec2(x, y)` straight to a drawing operation can produce an error about `Vec2?`. The constructor can fail. Check the first result before using it.

```luau
local position, err = L.Math.vec2(x, y)
if err or not position then return end
L.Draw.text("Ready", position, ink, {size = 24})
```

Here `ink` is a validated color and the callback runs in the draw phase. Keep imports literal and remove `--!nocheck` or `--!nonstrict` header directives before analysis. The Luau analyzer requires `main.luau`. Type checking cannot prove runtime access, callback timing, gameplay behaviour or safety. Dynamic access and explicit type casts can hide mistakes.

## A focused reference for AI

```sh
python3 tools/sdk.py context --profile rider-v1 --package examples/dial --operation Input.focus
python3 tools/sdk.py context --profile rider-v1 --package examples/rider --operation Player.ped --operation Ped.isRagdoll
python3 tools/sdk.py context --profile hud-v1
```

The first command includes the task and lease helpers needed to consume the result and give control back. The second explicitly includes the read that provides a character reference. The third returns the whole HUD profile. Use `--operation` repeatedly for related calls. An unknown, unsupported or undeclared operation fails the whole request. Use `sdk.py find --profile rider-v1 seat` to look up exact spelling.

The JSON output uses `format` value `leonida-context-v1`. Successful output contains public contract data and optionally the declared permission names. It omits the package path, author, source and manifest text. Errors go to standard error and can include paths. Check the exit code before sharing a result.

| Field | Meaning |
|---|---|
| `profile`, `status`, `liveVerified`, `runtime` | Development target and evidence limits. |
| `declared` | Requested permissions in the package manifest, or `null` if no package was supplied. An empty array keeps baseline calls only. |
| `requested`, `helpers` | Explicit calls and extra lifecycle, support, task and lease helpers. Both are empty when returning the entire selection. The tool cannot infer every prerequisite, such as a vehicle read. |
| `operations`, `types` | Exact signatures, ordered parameters, results, phases, errors and referenced types. The second return is always a possible `Error`. |
| `operations[name].ranges` | Selected numeric parameter limits as inclusive pairs. A null upper value means there is no separate maximum here. Type and runtime constraints still apply. |
| `permissions`, `implicitErrors`, `errors` | Permissions used by the included calls and possible failures. Check `SDK.supports` and `SDK.has` separately at runtime. |
| `limits`, `sourceLimits` | Profile budgets and package source limits. A shared HUD budget covers every active mod. |

See [AI authoring](../../ai/AUTHORING.md) for the workflow from design to testing.

## Optional compiler checks

With local trusted tools, run the following command to typecheck generated Luau modules and sample clients across all profiles. The workflow also checks the Luau examples and starters, rejects an attempt to take controller focus without permission and catches errors across files and in unused modules.

```sh
python3 tools/verify_editors.py --analyzer luau-analyze --luac luac5.4
```

Pass just `--luac` for Lua 5.4 packages or just `--analyzer` for Luau. With both, the workflow also checks the generated LuaLS syntax and the examples shared by both languages. Test actual completion in your editor separately. The workflow never launches a mod or installs dependencies.
