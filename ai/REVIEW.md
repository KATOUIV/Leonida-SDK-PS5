# Review report template

- **Target** — SDK version, language, mod ID and requested behaviour.
- **Evidence** — catalog revision, checks actually run and environment. Distinguish specification, local probe and observed game behaviour.
- **Permissions** — list each requested grant and the operation that needs it. Flag excess privileges and missing grants.
- **Ownership** — identify borrowed objects, created resources, active leases, committed one-shots and work still pending.
- **Interaction** — controls, conflicts, active phase, safe area and accessibility fallback.
- **Failure cases** — no player, wrong vehicle, stale target, lost grant, request refused, pending task, stop, reload and a second run.
- **Limitations** — missing host operations, unsupported input forms, untested paths and next acceptance test.

Never infer support from the manifest or silently turn a failed request into a success. Cite the public operation IDs that support the proposed behaviour.
