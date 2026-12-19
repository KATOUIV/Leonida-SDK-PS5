# Math

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Portable finite vector and layout helpers. Inputs are never mutated.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Math.clamp

`L.Math.clamp(value:number, low:number, high:number) -> number`

Clamp inclusively. Reject low greater than high.

- Permission `baseline`
- Allowed in start, tick, draw
- Additional errors none declared

### Math.distance

`L.Math.distance(a:Vec3, b:Vec3) -> number`

Euclidean distance in the input units.

- Permission `baseline`
- Allowed in start, tick, draw
- Additional errors none declared

### Math.dot

`L.Math.dot(a:Vec3, b:Vec3) -> number`

Return the three-component scalar product.

- Permission `baseline`
- Allowed in start, tick, draw
- Additional errors none declared

### Math.lerp

`L.Math.lerp(a:number, b:number, t:number) -> number`

Return a + (b - a) * t. Does not clamp t.

- Permission `baseline`
- Allowed in start, tick, draw
- Additional errors none declared

### Math.normalize

`L.Math.normalize(v:Vec3) -> Vec3`

Return a unit vector. Zero length is invalid.

- Permission `baseline`
- Allowed in start, tick, draw
- Additional errors none declared

### Math.rect

`L.Math.rect(x:number, y:number, width:number, height:number) -> Rect`

Create a rectangle. Dimensions must be nonnegative.

- Permission `baseline`
- Allowed in start, tick, draw
- `width` at least 0
- `height` at least 0
- Additional errors none declared

### Math.vec2

`L.Math.vec2(x:number, y:number) -> Vec2`

Create a finite pair.

- Permission `baseline`
- Allowed in start, tick, draw
- Additional errors none declared

### Math.vec3

`L.Math.vec3(x:number, y:number, z:number) -> Vec3`

Create a finite triple.

- Permission `baseline`
- Allowed in start, tick, draw
- Additional errors none declared
