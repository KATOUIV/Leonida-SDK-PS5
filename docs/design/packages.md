# Community mod packages

**Public beta 0.1.0 · PS5 story mode.** This document describes source packages and the broader host contract. The offline checker reviews a package without installing or running it. For installation, use [Studio](../guides/start.md) or the [Python exporter](../guides/export.md). Both can prepare Symbols v1 plugins for a compatible, separately installed host.

Use [init and pack](../guides/create.md) to create a folder, inspect the files and prepare a reproducible source ZIP for review. A ZIP is a transport for the folder. The checker and simulator still take the source directory.

For [Notices v1](../guides/notices.md), the optional `noticeAnchor` manifest field positions a package’s prompt and messages. It requires both `graphics.draw` and `hud.notify`. The default is `bottom-center`.

## A package you can share

Give each mod its own directory. Point the checker at the directory containing `manifest.json`. Its outer name is for readers. The host identifies the mod by the ID inside the manifest.

```text
road-notes/
  manifest.json
  main.luau
  scripts/
    units.luau
    ui/
      view.luau
      colors.luau
  assets/
    badge.png
    fonts/
      road.ttf
```

The smallest package contains the manifest and one entry file. Omit directories you do not use. Keep source control metadata, editor settings, screenshots, saved state and distribution notes outside the package. Distribute any required license texts and attribution alongside the package directory. The manifest license covers the author's own work. Keep the [SDK terms](../../LICENSE.md) with any included SDK portions.

```json
{
  "id": "org.example.road-notes",
  "name": "Road Notes",
  "author": "Example Studio",
  "version": "1.2.0",
  "sdk": "0.1.0",
  "entry": "main.luau",
  "permissions": [
    "player.read",
    "vehicle.read",
    "graphics.draw",
    "graphics.assets",
    "storage.read",
    "storage.write"
  ],
  "description": "Show vehicle speed and remember a preferred unit.",
  "license": "LicenseRef-Example-Mod"
}
```

### Manifest contract

Use a UTF-8 JSON object without a byte order mark. Each key occurs once. Field names are case-sensitive. Unknown fields fail validation. The [JSON Schema](../../schemas/manifest.schema.json) describes the document. The [profile](../../spec/profile.json) and capabilities in [the module declarations](../../spec/modules/) determine host compatibility.

| Key | Required | Rule |
| --- | --- | --- |
| `id` | Yes | Up to 128 ASCII characters in at least three dot-separated labels. Start each label with a lowercase letter. Continue with lowercase letters, digits or hyphens. End with a letter or digit. |
| `name` | Yes | Display title, 1–80 characters. |
| `author` | Yes | Public author or team credit, 1–80 characters. |
| `version` | Yes | This mod's release number. Increment it for each published change. |
| `sdk` | Yes | Minimum supported SDK release. |
| `entry` | Yes | Exactly `main.lua` or `main.luau` at the package root. Include only the selected entry. |
| `permissions` | Yes | Up to 128 unique capability names from the SDK registry. Use an empty array for baseline calls alone. |
| `description` | No | One line explaining what the mod does, 1–512 characters. |
| `license` | No | Short license label, preferably an SPDX identifier, 1–80 characters. |

Display strings use Unicode code points. They must contain visible content and exclude C0 and C1 control characters and DEL. Readers should display the strings as plain text. An author credit or a reverse-DNS name alone provides no proof of authorship.

### Identity, updates and compatibility

Choose an ID in a namespace you maintain. Keep it when renaming the mod or updating it in place. Assign a new ID to an independent fork. Two installed directories claiming the same ID create a conflict. The host must ask the user to resolve it before either can start or see private data. An update that inherits storage needs explicit replacement approval. Recheck any new permissions.

Both release fields use `major.minor.patch`. Each part is a nonnegative decimal integer with no leading zero except the single digit zero. Ranges, prefixes, pre-release tags and build suffixes are outside this profile.

The host SDK version must be at least the requested minimum, comparing the three numbers in order. With major zero, both major and minor must match. From major one onward, the major must match. A release numbered `2.0.0` of your mod can still require SDK `0.1.0`.

| Requested SDK | Compatible host examples | Incompatible host examples |
| --- | --- | --- |
| `0.1.0` | `0.1.0`, `0.1.4` | `0.2.0`, `1.0.0` |
| `0.1.3` | `0.1.3`, `0.1.10` | `0.1.2`, `0.2.3` |
| `1.2.0` | `1.2.0`, `1.4.0` | `1.1.9`, `2.0.0` |

These versions illustrate the rule. The checker uses the version in the local profile. During execution, `L.SDK.version()` reports the negotiated SDK version.

## Source and dependencies

The entry selects Lua 5.4 or Luau for the entire package. Use the same extension in every local module. Save UTF-8 text source without NUL bytes. Bytecode, native libraries and mixed-language trees are unsupported. For a Lua port, remove Luau-specific syntax such as type annotations and compound assignments. For a Luau port, check numeric precision and language-specific libraries. Use strings for exact identifiers that might exceed the precision of a number.

Load the shared interface with `local L = require("@leonida/sdk")`. Bundle helper modules directly in `scripts/`. There is no dependency manifest, package manager, network resolution, cross-mod import, global module search or direct file API. Package-local imports follow these rules.

1. Begin with `./`, use forward slashes and omit the extension.
2. Resolve against the importing file's directory. The resolved module must remain under `scripts/`. Parent traversal is invalid.
3. Append the entry language's extension. Match the exact path and case. There is no automatic search for `init` files.
4. Evaluate a module once per VM during startup and cache its returned value. Return one value, typically a table. Missing modules, circular imports and initialization errors fail startup. Reload clears this cache.

| Importing file | Expression | File loaded |
| --- | --- | --- |
| `main.luau` | `require("./scripts/units")` | `scripts/units.luau` |
| `main.luau` | `require("./scripts/ui/view")` | `scripts/ui/view.luau` |
| `scripts/ui/view.luau` | `require("./colors")` | `scripts/ui/colors.luau` |
| `main.lua` | `require("./scripts/units")` | `scripts/units.lua` |

Code from another mod host may reference a different API. Port its event handlers, permissions and drawing calls explicitly. A matching extension only selects a language.

## Paths and sizes

All paths are relative to the package root after resolution. Use up to eight segments and 160 ASCII bytes including separators. Each segment contains 1–64 letters, digits, underscores, hyphens or dots. Dots cannot start or end a segment. Preserve case, including lowercase extensions. Paths colliding under ASCII case folding are invalid. Use regular files and directories only. Symlinks, device files, sockets and pipes are rejected. The host contract calls for a fixed package version during a run. Edit a separate working copy and reload after validation.

| Resource | Limit |
| --- | --- |
| Regular files including the manifest | 256 |
| Manifest | 16 KiB |
| Entry or one local source file | 128 KiB |
| Entry and local sources combined | 1 MiB |
| One PNG | 8 MiB |
| One static TrueType font | 2 MiB |
| All packaged assets combined | 32 MiB |

Sizes use the actual uncompressed files. One KiB is 1,024 bytes. These limits are separate from execution and decoded image budgets.

## What happens at load and stop

1. **Discover.** Read and check the package without executing it. Verify the SDK version, known permissions, file tree, unique identity and story-mode eligibility. A failed check leaves the package stopped.
2. **Ask for permissions.** Show the requested capabilities before first use and any expansion on update. A user can approve a subset. Check `L.SDK.has("vehicle.read")` before using optional features. Handle `DENIED` after a grant changes and `UNSUPPORTED` when the host lacks a feature. Never retry a denial automatically.
3. **Start.** Create one fresh VM for this mod. Evaluate the entry and its imports in the start phase. Register callbacks at module scope. Once the entry returns, call start handlers in registration order. A script can finish evaluation while its registered handlers remain active.
4. **Run.** Read snapshots and submit gameplay work in tick handlers. Poll outstanding tasks on later ticks. Draw handlers use snapshots and build a display list. A callback runs to completion without yielding. Keep tasks, handles and subscriptions inside the VM that owns them.
5. **Stop.** On manual stop, reload, fault, session change or shutdown, stop dispatching gameplay callbacks. When safe, run stop handlers in reverse order with the reason `stopped`, `reload`, `fault`, `session` or `shutdown`. Cleanup is bounded and best effort. The host cancels uncommitted work, releases owned resources and leases, and invalidates references. Starting new work and saving during stop are disallowed.
6. **Reload.** Revalidate the replacement and its grants before starting a fresh VM. Keep committed private settings. Drop old module caches, subscriptions and handles. If the replacement fails, show the error and keep it stopped. Leaving story mode ends the run.

## Private settings

The host owns a separate data directory for each installed mod. No path is exposed to scripts. Settings stay outside the package, persist across approved updates and survive ordinary stops. Include a small format version in your saved data if later releases need migration. Never put personal settings in a package you share.

| Call | Permission | Phase | Result |
| --- | --- | --- | --- |
| `L.Storage.get(key)` | `storage.read` | start, tick | A detached copy of the last committed value. A missing key yields `nil` without error. |
| `L.Storage.keys()` | `storage.read` | start, tick | Committed keys sorted by ascending ASCII bytes. |
| `L.Storage.set(key, value)` | `storage.write` | tick | A task whose successful result is `true` after atomic replacement. |
| `L.Storage.remove(key)` | `storage.write` | tick | A task returning `true` for deletion or `false` for an already absent key. |

Keys match `[a-zA-Z0-9._-]{1,64}` exactly. They are opaque names. Dots have no directory semantics. Values are JSON-compatible booleans, finite numbers, UTF-8 strings, dense lists or objects with string keys, nested at most 16 levels. Omit nulls, cycles, functions and handles. Allow up to 64 KiB of compact UTF-8 JSON per value and 1 MiB per package in total. Budget for both keys and values.

Save changed settings on a tick. Track the returned task until `L.Task.status(task)` leaves `pending`, then consume `L.Task.result(task)` once. Until success, readers see the previous committed value. A conflicting operation on the same key can return `BUSY`. Handle `LIMIT` by reducing the payload and `IO` by retaining unsaved changes in memory for the current run. A fault can skip stop handlers entirely.

## Images and fonts

Request `graphics.assets` to load packaged resources and `graphics.draw` to display them. Supply the complete package-relative filename including `assets/` and the extension. Start `L.Texture.load("assets/badge.png")` or `L.Font.load("assets/fonts/road.ttf")` in start or tick. Resolve the task on a tick before passing its handle to the renderer. Keep a fallback such as the built-in typeface while a task is pending or unavailable.

Use 8-bit RGB or RGBA PNGs up to 2,048 pixels per axis. The decoded texture budget is 16 MiB across at most 16 live textures. One 2,048 × 2,048 RGBA texture alone consumes that budget. Keep at most four static TrueType faces and four asset tasks in flight. Release unused resources with `L.Texture.release` and `L.Font.release` outside draw. The package asset tree accepts only PNG and TTF files. Host-provided sound names require no packaged audio.

## Offline preflight

From the repository root, run the checker with Python 3.10 or later. It uses only the standard library. The second command checks a standalone manifest fixture.

```sh
python3 tools/manifest.py path/to/road-notes
python3 tools/manifest.py --manifest-only tests/fixtures/packages/positive/minimal-lua.json
```

The checker accepts multiple paths. A package path can point to its directory or its `manifest.json`. Exit code zero means every input passed. A rejected input prints its path and reason and returns exit code one. For automation, import `validate(manifest, capabilities)` or `validate_package(path, capabilities)`. Pass the set of known capability names. Both return a list of diagnostics, empty on success.

The schema checks document shape. The checker adds installed SDK compatibility, capability membership, duplicate JSON key detection when reading files, path layout, source encoding and file sizes. It never evaluates scripts or decodes images or fonts. Import resolution, valid language syntax, resource decoding, runtime quotas, grants and identity conflicts across installations remain host checks. Passing preflight cannot establish that a mod works in a game.
