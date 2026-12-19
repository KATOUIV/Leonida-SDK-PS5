# Particle

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Short cosmetic effects with no damage, collision or persistent world state.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Particle.attach

`L.Particle.attach(effect:string, target:EntityRef, attachment:Attachment, style:ParticleStyle?) -> Task<Lease>`

Loop on an owned target or the local character at the given local pose. A missing socket fails.

- Permission `particle.play`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, NOT_FOUND, UNSUPPORTED, LIMIT, TIMEOUT

### Particle.burst

`L.Particle.burst(effect:string, pose:Pose, style:ParticleStyle?) -> Task<boolean>`

Start a one-shot effect within 100 m. Maximum eight bursts per second.

- Permission `particle.play`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, NOT_FOUND, UNSUPPORTED, LIMIT, TIMEOUT

### Particle.loop

`L.Particle.loop(effect:string, pose:Pose, style:ParticleStyle?) -> Task<Lease>`

Start a loopable effect within 100 m. Maximum eight loops per mod including attached effects.

- Permission `particle.play`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, NOT_FOUND, UNSUPPORTED, LIMIT, TIMEOUT

### Particle.update

`L.Particle.update(effect:Lease, style:ParticleStyle) -> Task<boolean>`

Replace the style of a running loop, keeping its current placement.

- Permission `particle.play`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, UNSUPPORTED
