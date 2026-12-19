# Public game operations and native coverage

[Offline lookup and source generation](../guides/directory.md) cover stable public IDs. A generated function calls only existing typed SDK operations.

**Public beta 0.1.0.** [Motion v1](../guides/motion.md) offers 40 logical animation presets and two metadata aliases for `Animation.current`. Both names are migration hints for the same typed operation. An SDK operation is a behaviour a host can promise. It can correspond to one underlying feature, several steps or a pure library calculation. Operation counts never measure underlying function coverage.

[Canvas v4](../guides/canvas-v4.md) retains the two Motion v1 names and adds twenty discovery names. [Status v1](../guides/status.md) retains all 22 and adds seven names for local health, pursuit level, reference validity and entity type. [Controls v1](../guides/controls.md), [Analog v1](../guides/analog.md) and [Canvas v5](../guides/canvas-v5.md) keep the same names. The migration hint for `GET_CONTROL_NORMAL` covers stick input and adds no discovery alias. These 29 aliases describe typed calls. Two health aliases lead to the same `Player.vitals` record. Neither alias extends access beyond the local character.

[Rider v1](../guides/rider.md) adds two names, bringing discovery to 31. They describe the current character’s seat and ragdoll state. Only the local player is observable in this profile. A missing seat gives no evidence that the player is driving.

The [static migration index](../../api/migration.md) is deliberately broader. Some entries explain why the original behaviour cannot be implemented in a selected profile. The [source review guide](../guides/migration.md) describes the two static passes and their limits. Only records with explicit discovery membership enter runtime metadata. Only the name, typed operation, capability and SDK version cross that boundary.

## Public boundary

Authors use typed operations such as `Vehicle.repair`. The host resolves identity, enforces ownership and checks the result. No raw invocation function, arbitrary hash, pointer, offset, process access, executable payload, lookup by internal index or memory layout belongs in this SDK. The community catalog should compile and run its checks without access to any game or private repository.

A host may publish a stable, symbolic alias for an already reviewed typed operation. `Native.describe(name)` returns public metadata only. `Native.aliases(operation)` supports migration and discovery. Reading a name grants no right to perform the action. Both use a closed public allowlist. Unknown or unpublished names produce the same empty answer. Public names may change through deprecation, never by silently redirecting an alias to another effect.

`Catalog.browse` handles authored content such as approved vehicle models and animation clips. A page is bound to the query, profile and generation. A different prefix or generation invalidates its opaque cursor. An ordinary end of results has no cursor. `Catalog.find` checks an exact ID. Never derive IDs from file names, numeric values or examples for a different game. A missing catalog entry is a normal condition to explain to the player. A supported kind does not imply every asset is present.

## Graduation process

1. **Request** a gameplay outcome with an author story, desired type, input ranges, ownership and failure behaviour. Community proposals need no private technical data.
2. **Specify** the smallest typed surface. Document reads, actions, permissions, retention, conflicts, deadlines and cleanup. Prefer a reusable operation over a special case for one script.
3. **Simulate** success, invalid input, no grant, losing the target mid-request, replay, cancel, expiry, partial completion and restoration. Produce a deterministic public test description.
4. **Review and verify privately** with the correct platform profile. A host should withhold an operation if a precondition or rollback cannot be proved. Successful syntax or simulation cannot graduate a live operation.
5. **Publish metadata only after approval.** Include a public operation ID, documented signature, supported profiles, first version, evidence level, reason for any limitation and a migration note. Exclude all private implementation details. Withdraw broken support on a new profile until it is rechecked.

| Evidence level | Author interpretation |
|---|---|
| proposed | Specification exists. No implementation promise. |
| simulated | A deterministic test double covered the documented cases. |
| integrated | The host accepts this contract in a controlled environment. |
| liveVerified | Verified on exactly the listed host profile. |
| unavailable | Host intentionally withholds this operation. |

The full catalog records proposed contracts. A profile identifies the operations to target. Check `SDK.supports` for availability and `SDK.has` for permission in the running host. A change to a local grant leaves the public specification unchanged.

## Compatibility

`@leonida/sdk` is the canonical import. Optional compatibility adapters for other frameworks belong in separate versioned packages with permission mapping, documented omissions, license review and tests against unmodified examples. Do not equate their UI systems, object handles or task ordering. Never silently substitute fabricated success for an unimplemented operation. The initial spec makes no compatibility claim for third-party scripts or previous host prototypes.
