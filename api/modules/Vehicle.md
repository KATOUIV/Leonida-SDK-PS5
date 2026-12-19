# Vehicle

**Public beta 0.1.0 · experimental API · PS5 story mode**

Symbols v1 targets GTA VI 1.0.2.1 with the separately supplied Leonida Menu v0.7.1 and Lua4u v13. The desktop simulator covers a broader API. Pursuit v1 is simulation only.

Road vehicle creation, telemetry and temporary customization. Occupancy never changes ownership.

[All modules](../README.md) · [Types](../types.md) · [Calling convention](../../docs/design/architecture.md)

Each call also returns an optional Error. Common errors are implicit.

### Vehicle.class

`L.Vehicle.class(vehicle:VehicleRef) -> VehicleClass`

Read the vehicle family.

- Permission `vehicle.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Vehicle.condition

`L.Vehicle.condition(vehicle:VehicleRef) -> VehicleCondition`

Read normalized condition and operational state.

- Permission `vehicle.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Vehicle.customize

`L.Vehicle.customize(vehicle:VehicleRef, parts:VehicleStyle[]) -> Task<Lease>`

Apply 1–16 distinct compatible customization slots atomically after loading their parts.

- Permission `vehicle.appearance`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, NOT_FOUND, CONFLICT, LIMIT, TIMEOUT

### Vehicle.door

`L.Vehicle.door(vehicle:VehicleRef, index:integer, open:boolean) -> Task<Lease>`

Temporarily open or close a supported door, zero-based 0–15. Refuse during entry or exit.

- Permission `vehicle.write`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, UNSUPPORTED, BUSY, CONFLICT, LIMIT

### Vehicle.driver

`L.Vehicle.driver(vehicle:VehicleRef) -> PedRef?`

Read the confirmed driver or nil if unoccupied or driverless.

- Permission `vehicle.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Vehicle.engine

`L.Vehicle.engine(vehicle:VehicleRef, running:boolean) -> Task<Lease>`

Request an engine state while the vehicle remains operable. Release when the engine fails.

- Permission `vehicle.write`
- Allowed in tick
- Additional errors STALE_HANDLE, NOT_OWNED, UNSUPPORTED, CONFLICT, LIMIT

### Vehicle.engineRunning

`L.Vehicle.engineRunning(vehicle:VehicleRef) -> boolean`

Read whether the motor is running. Unsupported on unpowered vehicles.

- Permission `vehicle.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE, UNSUPPORTED

### Vehicle.entity

`L.Vehicle.entity(vehicle:VehicleRef) -> EntityRef`

Convert to a common reference.

- Permission `vehicle.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Vehicle.gear

`L.Vehicle.gear(vehicle:VehicleRef) -> integer?`

Read current gear, −1 reverse, 0 neutral, positive forward, nil when unavailable.

- Permission `vehicle.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Vehicle.lights

`L.Vehicle.lights(vehicle:VehicleRef, mode:LightMode) -> Task<Lease>`

Override headlights on a compatible vehicle.

- Permission `vehicle.write`
- Allowed in tick
- Additional errors STALE_HANDLE, NOT_OWNED, UNSUPPORTED, CONFLICT, LIMIT

### Vehicle.paint

`L.Vehicle.paint(vehicle:VehicleRef) -> VehiclePaint?`

Read public body paint or nil for an unpaintable vehicle.

- Permission `vehicle.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Vehicle.paintBody

`L.Vehicle.paintBody(vehicle:VehicleRef, paint:VehiclePaint) -> Task<Lease>`

Apply a complete temporary body paint to an owned vehicle.

- Permission `vehicle.appearance`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, UNSUPPORTED, CONFLICT, LIMIT

### Vehicle.refuel

`L.Vehicle.refuel(vehicle:VehicleRef, fraction:number?) -> Task<boolean>`

Top up a compatible tank to a fraction from 0 to 1, default 1. Never removes existing fuel.

- Permission `vehicle.write`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, STALE_HANDLE, NOT_OWNED, UNSUPPORTED

### Vehicle.repair

`L.Vehicle.repair(vehicle:VehicleRef) -> Task<boolean>`

Repair engine, body and tyres when owned or driven by the local player. Confirm condition after the repair settles. Never refuel.

- Permission `vehicle.repair`
- Allowed in tick
- Additional errors STALE_HANDLE, NOT_OWNED, DENIED, BUSY, TIMEOUT

### Vehicle.seats

`L.Vehicle.seats(vehicle:VehicleRef) -> VehicleSeat[]`

List known seats in ascending index order, including empty seats.

- Permission `vehicle.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Vehicle.spawn

`L.Vehicle.spawn(spec:VehicleSpawn) -> Task<VehicleRef>`

Stream, create and confirm an unoccupied road vehicle within 150 m on clear dry ground. Maximum 8 live per mod.

- Permission `vehicle.spawn`
- Allowed in tick
- Additional errors INVALID_ARGUMENT, NOT_FOUND, DENIED, LIMIT, BUSY, TIMEOUT

### Vehicle.speed

`L.Vehicle.speed(vehicle:VehicleRef) -> number`

Read nonnegative speed in metres per second from the current snapshot.

- Permission `vehicle.read`
- Allowed in tick, draw
- Additional errors STALE_HANDLE

### Vehicle.styles

`L.Vehicle.styles(vehicle:VehicleRef, slot:string) -> string[]`

List compatible public variants in stable name order. Unknown slot returns an empty list.

- Permission `vehicle.read`
- Allowed in tick, draw
- Additional errors INVALID_ARGUMENT, STALE_HANDLE

### Vehicle.upright

`L.Vehicle.upright(vehicle:VehicleRef) -> Task<boolean>`

Settle a stationary unoccupied road vehicle on its wheels at the current location. Refuse blocked surfaces.

- Permission `vehicle.write`
- Allowed in tick
- Additional errors STALE_HANDLE, NOT_OWNED, BUSY, TIMEOUT
