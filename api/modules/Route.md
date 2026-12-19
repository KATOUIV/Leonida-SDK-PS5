# Route

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Navigation and display independent of the player’s map waypoint. Guidance never drives the vehicle.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Route.plan

`L.Route.plan(origin:Vec3, destination:Vec3, mode:RouteMode?, via:Vec3[]?) -> Task<RoutePlan>`

Compute a route with 0–8 ordered intermediate stops. Default driving. Total straight-line legs must not exceed 20000 m.

- Permission `route.plan`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, NOT_FOUND, LIMIT, BUSY, TIMEOUT

### Route.progress

`L.Route.progress(route:Lease) -> RouteProgress`

Read progress against the owned route from the latest position snapshot.

- Permission `route.display`
- Allowed in tick, draw
- Additional errors STALE_HANDLE, NOT_OWNED, NOT_READY

### Route.reroute

`L.Route.reroute(route:Lease) -> Task<boolean>`

Recalculate from the player through remaining stops to the original destination. Keep the prior route on failure.

- Permission `route.display`
- Allowed in tick
- Additional errors STALE_HANDLE, NOT_OWNED, NOT_FOUND, LIMIT, BUSY, TIMEOUT

### Route.show

`L.Route.show(plan:RoutePlan, color:Color?) -> Task<Lease>`

Display one verified route in the navigation layer. Use the host accent by default. Never overwrite an active story route.

- Permission `route.display`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, DENIED, NOT_READY, CONFLICT, LIMIT
