# Create your first mod

For a first mod without a terminal, [open Studio and try the greeting](start.md). This guide covers the Python tools for source folders, testing and reproducible archives. Use [Export](export.md) to prepare files for the game.

You may share free mods under the [SDK license](../../LICENSE.md). Preserve SDK notices and keep local `.grant` files private. The Community License prohibits paid mods and separate SDK distribution.

For an editable two-page controller and icon sheet use [the symbols starter](symbols.md) with Canvas v5 or its descendants.

Use Python 3.10+ and its standard library. Run these commands from the SDK root. A Lua or Luau interpreter is needed only for a local simulation. There is no game connection in this workflow.

## Start with two files

Choose a new folder for the source package. Choose your own package ID and public author name. This example targets the small [HUD v1](hud.md) profile.

```sh
python3 tools/sdk.py init ../HelloPanel --id org.example.hello --name "Hello Panel" --author "Example Studio" --language luau --template hud --profile hud-v1
python3 tools/sdk.py inspect ../HelloPanel --profile hud-v1
```

Open `../HelloPanel/manifest.json` and `../HelloPanel/main.luau`. The entry draws a dark panel with three mint bars and a HELLO label. Try changing the text or the RGB channels in `accent`. The input values from the command line go only into the manifest. Initial mod version is `0.1.0`. Keep the ID stable when updating your mod.

| Choice | Result |
| --- | --- |
| `--language lua` | Create `main.lua` for Lua 5.4. |
| `--language luau` | Create `main.luau` for Luau. |
| `--template blank` or no template flag | [Blank](../../templates/blank.lua) logs `Started` followed by the mod ID at startup. It requests no permissions. |
| `--template symbols --profile symbols-v1` | [Gallery](game-symbols.md) with game artwork. See [local export](export.md). |
| `--template hud` | [HUD](../../templates/hud.lua) requests `graphics.draw` and hides when the grant or space is missing. |

The blank and HUD entries share syntax across both languages. They leave layout, logic and navigation up to you. Add a module under `scripts/` only on a [profile](../../api/compatibility.md) that supports local imports. Add new permissions only when the code uses them. Check the [editor guide](editors.md) for type hints.

`init` refuses an existing destination, including an empty folder. For an existing project, run [inspection](inspect.md) directly. Profiles select checks for one invocation. Pass the same profile to each tool.

## Preview a reviewed entry

Read the generated files, their dependencies and the [runtime](../../runtime/) before running any code. The [simulator](simulator.md) runs with your computer account's privileges and has no sandbox. Only use `--trusted` after your own review. For unfamiliar packages stick to static inspection.

```sh
python3 tools/simulate.py ../HelloPanel --profile hud-v1 --trusted --interpreter luau --fixture fixtures/default.json --out ../hello-trace.json
python3 tools/render.py ../hello-trace.json --frame 0 --out ../hello.svg
```

For the Lua version use `--interpreter lua5.4`. You can also supply the path to a trusted local interpreter. Open `hello.svg` in a browser. The unchanged HUD draws six commands in each of the three default frames. The blank project produces one startup log and three empty frames. Keep previews, test inputs and logs outside the package.

## Export the HUD for local use

For the unmodified HUD starter, keep `--profile hud-v1`. The project display name is `Hello Panel`. Use `HelloPanel` without a space for the output file.

```sh
python3 tools/export_plugin.py ../HelloPanel --profile hud-v1 --name HelloPanel --plan
```

Review [the plan](export.md#check-the-target-and-size) and the source. If the script fits and you approve the drawing permission, export to a new directory and verify it.

```sh
python3 tools/export_plugin.py ../HelloPanel --profile hud-v1 --name HelloPanel --allow graphics.draw --out ../HelloPanel-export
python3 tools/export_plugin.py ../HelloPanel --profile hud-v1 --name HelloPanel --allow graphics.draw --verify ../HelloPanel-export
```

HUD v1 produces just `HelloPanel.luau` or `HelloPanel.lua`. It uses no `.grant` file. A compatible HUD host is required. The blank starter has no permissions, so omit `--allow graphics.draw` for that template.

## Prepare a source ZIP

Use a fresh filename outside the project. Its parent folder must exist. These commands do not execute Lua, install a mod or send files anywhere.

```sh
python3 tools/sdk.py pack ../HelloPanel --profile hud-v1 --out ../HelloPanel-0.1.0.zip
python3 tools/sdk.py pack ../HelloPanel --profile hud-v1 --verify ../HelloPanel-0.1.0.zip
```

Read the JSON file list, declared permissions, byte counts, SHA-256 digests and warnings. Review every source, including unused modules. This is a ZIP of the original project for review. It contains no added runtime, approval, signing data or installation instructions. A finished single-file script has a separate [bundle measurement](inspect.md#distinguish-budgets-from-usage).

- The two files sit at the archive root. Any allowed subfolders retain their relative paths. Empty directories are omitted. The packer preserves original bytes, sorts paths and fixes ZIP timestamps and file modes. Entries use no compression. Identical project files yield identical archives regardless of parent directory or modification time.
- `--verify` rebuilds the expected bytes from a local directory and compares them directly. It never unpacks the supplied archive. Recompressing a ZIP can change its bytes. Matching confirms reproducibility against the supplied source tree only. Review authorship, permissions, licensing and behaviour separately.
- Static checks catch unsupported profile calls, missing literal imports, cycles, invalid paths and unexpected files. A dynamic import can still produce only a warning. Read warnings before sharing. Omit the profile only when checking the full simulator API. It includes capabilities that experimental profiles exclude.

Exit code 0 means the requested static action passed. Code 1 indicates a validation, filesystem or comparison error. Code 2 indicates incorrect command arguments. Existing projects and archives are never overwritten.
