# Texture

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Package-local static images with explicit ownership. Source dimensions use pixels.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Texture.load

`L.Texture.load(path:string) -> Task<TextureRef>`

Load an 8-bit RGB or RGBA PNG from assets/. Up to 8 MiB per file, 2048 pixels per axis and 16 MiB decoded across 16 textures per mod.

- Permission `graphics.assets`
- Allowed in start, tick
- Additional errors INVALID_ARGUMENT, NOT_FOUND, UNSUPPORTED, LIMIT, IO, CANCELLED

### Texture.release

`L.Texture.release(texture:TextureRef) -> void`

Invalidate an owned image for future requests. Already accepted display lists retain it as needed.

- Permission `graphics.assets`
- Allowed in start, tick, stop
- Additional errors STALE_HANDLE, NOT_OWNED

### Texture.size

`L.Texture.size(texture:TextureRef) -> TextureSize`

Read the original width and height in pixels of a loaded image.

- Permission `graphics.assets`
- Allowed in start, tick, draw
- Additional errors STALE_HANDLE, NOT_OWNED
