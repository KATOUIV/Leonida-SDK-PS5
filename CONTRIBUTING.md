# Contributing to Leonida SDK

## Questions and bug reports

Use **Issues → New issue** for a bug report or feature request. Tell us which version you used and whether you saw the problem in Studio, the simulator or PS5 story mode. A small script that reproduces the problem is more useful than a large archive. Include only code you have permission to share.

Keep credentials, console details, private logs, personal paths, game files, binaries and `.grant` files out of issues and pull requests. Report sensitive problems privately to the maintainers.

## Pull requests

1. Read the [Community License](LICENSE.md). You retain your rights to your own work and submit it under the contribution terms in section 5.
2. Fork the repository on GitHub. Create a branch for one change and describe the user problem. For an API change, discuss the proposal in an issue first.
3. Edit the sources, update affected guides and add focused tests. Rebuild generated files. For new package files, review the entries in `tools/preview_files.txt` and update its SHA-256 in `tools/preview_bundle.py`. Preserve the exact allowlist.
4. Open a pull request against the default branch. Explain how to try your change and what remains untested. Use the checklist in the pull request template.

The automated workflow checks the registry, generated files, static examples, tests and package inventory. It does not publish releases or run submitted mods. Never run unreviewed code in the local simulator.

## Changing the API

1. Write down a feature a mod author needs, including a way to turn it off. Check `python3 tools/sdk.py find keyword` and explain why existing operations cannot express it.
2. Describe the minimum permission, lifecycle phase, parameters, units, defaults, result, failure modes, ownership and cleanup. State how an author detects availability. Include a small Lua or Luau example with missing-grant behaviour.
3. Edit the appropriate file in [spec/modules](spec/modules/). Follow [FORMAT.md](spec/FORMAT.md). Use one definition for both languages. Model a new action as a typed task and an ongoing override as a lease.
4. Add success, denial, timeout, invalidation, stop and reload cases. Update the design guide and changelog. Do not import data, offsets, platform-specific calls or undocumented identifiers from another repository.
5. Regenerate and test from the project root.

```sh
python3 tools/build.py
python3 tools/build.py --check
python3 tools/sdk.py check examples/*/
python3 -m unittest discover -s tests -v
```

Compare catalog changes by operation ID. A removed name, narrowed type, stronger permission, phase restriction, changed default or different cleanup behaviour can break an existing mod. Require an explicit migration path. During 0.x, use a minor version bump for breaking changes and patch increments for compatible changes. Revisit the host compatibility table, fixtures, types and package examples together.

## Proposal template

- **User goal** and a minimal interaction.
- **Signature** and a complete manifest permission list.
- **Input domain** including units, option defaults and limits.
- **Observed state** and validity period of returned references.
- **Commit** point, conflict policy, cancellation and release.
- **Example** showing a fallback and a second run.
- **Evidence** with untested cases labeled.

Review public outputs and generated context before sharing anything externally. No build step publishes files.
