# Inspect a package without running it

Use `inspect` to review one [mod package](../design/packages.md) before deciding whether to run it. The command reads the manifest and source files and prints a JSON report. It works offline with Python 3.10+ and the standard library. It does not start a Lua or Luau interpreter.

## Compare profiles or require one

Run these commands from the SDK root. Point the inspector at the folder containing `manifest.json`. Save reports outside the package.

```sh
python3 tools/sdk.py inspect examples/routecard
python3 tools/sdk.py inspect examples/routecard --profile canvas-v3 > routecard-report.json
```

**Without `--profile`**, the report includes diagnostics for every development profile. Exit code 0 means the general package checks and import checks passed. It is possible to get 0 even when every profile reports problems.

**With `--profile canvas-v3`**, exit code 0 also requires the package to pass the [Canvas v3](canvas-v3.md) checks. Use this form in automation when a specific profile is required.

[Route Card](../../examples/routecard/main.lua) calls `Font.measure`, `Draw.polyline` and `Draw.circle`. Expect an empty diagnostic list for `canvas-v3`. Canvas v2 lacks those operations. The inspector still sees the calls even though the script checks availability before using them.

## Read the report

| JSON field | What to review |
|---|---|
| `package` | `id` and `entry` from the manifest. Route Card uses `org.example.routecard` and `main.lua`. |
| `files` | Each source file's `path`, size in `bytes` and `sha256`. Compare hashes with a previously reviewed copy to spot changes. A matching hash alone establishes neither authorship nor safety. |
| `sizes` | Raw source sizes, file count, manifest and asset sizes. A missing or incomplete package tree can leave this field `null`. |
| `budgets` | Limits for the selected profile, or for each profile if none is selected. Actual VM usage remains unknown. |
| `bundle` | Size and digest of an explicitly supplied finished file. Without a file this is `null`. |
| `imports` | Each import's `file`, `line` and `target`. The target is `@leonida/sdk` or a local path resolved relative to the importing file. |
| `calls` | Each detected SDK call's `file`, `line` and `operation`. Follow these locations back to the source. |
| `permissions` | The manifest's requests and the permissions inferred from detected calls. |
| `profiles` | A map from profile names to lists of preflight diagnostics. An empty list means the inspector found no static conflicts for that profile. |
| `errors`, `warnings` | Review failures and unresolved questions, including imports that the inspector cannot determine statically. |

Compare `permissions.declared` from the manifest with `permissions.observed` from recognized operations. A `missing` permission appears in the observed set only. An `unobserved` permission appears in the declared set only. Review the relevant code and decide which operations the package actually needs. Never add, remove or grant permissions automatically from this report.

## Read the byte counts

```sh
python3 tools/sdk.py inspect examples/stopwatch --profile canvas-v2
```

Look at `sizes` first. The inspector counts bytes on disk, including any UTF-8 byte order mark in source and both bytes of each CRLF line ending. The count includes unused modules. The manifest and assets have separate limits.

| Fields in `sizes` | Interpretation |
|---|---|
| `sourceFiles`, `sourceBytes` | Number and combined size of the entry and all local source files. |
| `largestSourceBytes`, `sourceFileLimitBytes`, `sourceFileOverBytes` | Largest source, the 131,072-byte ceiling for one file and the largest excess. Check `errors` for offending paths. |
| `sourceLimitBytes`, `sourceRemainingBytes`, `sourceOverBytes` | The 1,048,576-byte total source limit, unused source allowance and excess. The last two values never go below zero. |
| `manifestBytes`, `assetBytes` | Raw bytes of the manifest and the combined packaged assets. These exclude filesystem overhead. |

For example, eight source files of exactly 128 KiB each fill the 1 MiB source allowance. A single 129 KiB file fails the individual limit even when the remaining files are tiny. A size error can leave `files` empty because source analysis stops after package validation. Use `sizes` and `errors` to diagnose the failure.

## Measure a finished bundle

If you have an assembled file, supply its path explicitly. Replace the last argument below with your own file outside the source package.

```sh
python3 tools/sdk.py inspect examples/stopwatch --profile canvas-v2 --bundle build/Stopwatch.luau
```

The command requires one profile with a declared `bundleBytes` limit. [Canvas v2](canvas-v2.md) and its extensions allow 1 MiB for the **entire finished file**, including runtime and packaging overhead. Use a regular file with the same lowercase `.lua` or `.luau` suffix as the package entry. Missing files, symlinks, directories, special files, mismatched extensions, empty files and oversized files fail inspection with exit code 1.

Read `bundle.bytes` against `bundle.limitBytes`. The report shows `remainingBytes` and `overBytes` for that file. A file of 1,048,577 bytes exceeds a 1 MiB limit by one byte. Its `sha256` is `null` because the inspector rejects oversized and empty files before reading their contents. An unreadable or invalid path leaves `bundle` null.

For a file within the size limit, the inspector computes SHA-256 over the exact bytes without parsing or executing them. It cannot confirm which sources produced the file, validate its payload or verify its author. `identityVerified` stays false. Compare the digest against an independently trusted reference, review the source and verify the build separately. A digest conveys no permission to run code or grant access.

## Distinguish budgets from usage

In `budgets["canvas-v2"]`, `sourceFileCountLimit` is 32 and `bundleBytes` is the finished file ceiling. `vmBytes` is the per-script memory budget of 16 MiB. The simulator defaults to 8 MiB where a profile has no override. **`vmUsedBytes` is always null** because inspection never starts the interpreter. A null `bundleBytes` or `activeScripts` means the profile does not specify that limit.

The source allowance cannot predict the assembled size. The simulator also adds test data and its own runtime, so the size of its temporary script cannot stand in for the final file. A separate transport payload may have its own overhead. Only the file supplied to `--bundle` is measured.

For Canvas v2 and its extensions, `activeScripts` is 16 and `drawCommands` is 72. These are development targets. Adding individual VM ceilings cannot establish actual memory use or available capacity. Use [the compositor](compose.md#check-every-draw) with matching traces to examine the shared drawing budget. A shared HUD preview gives no measurement of live VM memory.

## Trace a local import

```sh
python3 tools/sdk.py inspect examples/stopwatch
```

The [stopwatch entry](../../examples/stopwatch/main.luau) imports `@leonida/sdk` and uses `require("./scripts/panel")`. Look for `scripts/panel.luau` in the import targets. Follow the [panel module](../../examples/stopwatch/scripts/panel.luau) to find `Draw.gradient` in its calls. The inspector scans **all sources in the package**, including modules the entry never loads.

A missing local file, an invalid import path or a potential cycle among literal imports fails inspection. For a cycle, follow the reported files and lines until a path returns to an earlier module. A conditional import can form such a cycle even if a particular run would skip it. Dynamic imports produce warnings when detected.

## See why the exit code can change

```sh
python3 tools/sdk.py inspect examples/settings
python3 tools/sdk.py inspect examples/settings --profile canvas-v3
```

[Settings](../../examples/settings/main.lua) calls `Storage.get` and `Storage.set`. Its manifest requests `storage.read` and `storage.write`. The first command should exit 0. [Settings v1](settings.md) accepts both operations. The second should return a nonzero exit code because Canvas v3 excludes them.

## Know the limits of the scan

The inspector looks for direct calls written as `L.Module.method(...)` and simple literal imports such as `require("./panel")` or `require('./panel')`. Aliases, comments and expressions can cause missed or misleading matches. A listed call may never execute.

Empty diagnostic lists cover static checks of files, operation names and permissions. They cannot establish valid style options, correct callback phases, runtime grants, resource use or game support. Read unfamiliar source yourself and keep it on the static review path.
