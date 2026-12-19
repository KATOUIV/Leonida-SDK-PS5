# Source format

One JSON document per domain under `spec/modules/`. Use English. This is a draft 0.1.0, status proposed for ALL declarations. Example of the format (illustrative, not a second registry):

```json
{
  "capabilities": {"vehicle.read":"Read visible vehicle state.","vehicle.write":"Request vehicle repairs."},
  "types": {
    "VehicleRef":{"kind":"handle","doc":"Borrowed vehicle reference."},
    "Seat":{"kind":"enum","values":["driver","frontRight"],"doc":"Logical seat."},
    "CarInfo":{"kind":"record","fields":{"name":"string","seat":"Seat?"},"doc":"Last observed state."}
  },
  "modules": {
    "Vehicle": {
      "doc":"Vehicle telemetry and ownership.",
      "functions":[
        ["speed(vehicle:VehicleRef) -> number","vehicle.read","tick|draw","Speed in metres per second from the current snapshot.","STALE_HANDLE"],
        ["repair(vehicle:VehicleRef) -> Task<boolean>","vehicle.write","tick","Schedule repair of a vehicle controlled by the local player.","STALE_HANDLE|BUSY"]
      ]
    }
  }
}
```

All three top-level objects are required. The module name is a PascalCase namespace on `local L = require("@leonida/sdk")`. Every function uses a dot call, never a method. Use lowerCamelCase and no Lua keywords. Each function is an array of exactly five strings. Signature syntax is `name(param:Type, other:Type?) -> Type`. No defaults, overloads, trailing comma, nested generics or multiple returns. A trailing `?` on a parameter means optional. All optional parameters come last. For records it means optional field. Return `Type?` denotes an ordinary absence. `void` only as a direct return. Use `Type[]` for dense lists. Allowed primitives are boolean, number, integer, string, void. Use `Task<Type>` for async requests with one concrete result type. Use named record/enum/handle for the rest. Type names are globally unique PascalCase. Records cannot be recursive. No free-form tables except built-in Json. Enum strings are case sensitive. No arbitrary addresses, raw native calling or internal identifiers.

Column 2 specifies a primary capability declared in the registry or "-" for baseline. Declare additional required grants per operation in profile.alsoRequires. The complete generated permissions array is normative. Use lowercase dotted names e.g. vehicle.spawn, graphics.draw, input.read. Column 3 is a pipe-separated subset of start|tick|draw|stop without spaces. Column 4 gives action, units, range/default/constraints where relevant. Column 5 is "-" or a pipe-separated list of additional errors from INVALID_ARGUMENT, WRONG_PHASE, UNSUPPORTED, DENIED, NOT_READY, STALE_HANDLE, NOT_FOUND, NOT_OWNED, LIMIT, BUSY, CANCELLED, TIMEOUT, CONFLICT, IO, INTERNAL. Common errors are implicit. Synchronous functions return their primary value and optionally a second Error value on failure (nil, err). A successful void operation has no useful primary result. Errors from async operations are available on completion. Intentional absence is nil with no error. In examples use `local v, err = L.Player.vehicle()` etc.

Shared types provided by core (do not duplicate): Vec2 {x,y}, Vec3 {x,y,z}, Rect {x,y,width,height}, Color {r,g,b,a} integers 0..255, Lease, Subscription, Json, Error, Frame {delta:number, time:number, width:integer, height:integer}, Tick {delta:number, time:number, sequence:integer}. delta in seconds, time in monotonic milliseconds. Core provides L.Events.onStart(fn), onTick(fn), onDraw(fn), onStop(fn); callback receives respectively no args, Tick, Frame, reason string. L.Task.status(task), L.Task.result(task), L.Task.cancel(task), L.Lease.release(lease), L.Events.off(subscription), L.Debug.log(message), L.SDK.has(capability), L.Math.vec2(x,y), L.Math.vec3(x,y,z), L.Math.rect(x,y,width,height). Registration at module top level counts as start. Baseline read APIs and callbacks are snapshot only in draw. Commands that change gameplay require tick. Draw callbacks are independent from tick, renderer replays the last completed draw list. Optional draw requests must never require synchronous game access.

Scripts use manifest.json, main.lua or main.luau. Use 0.1.0, one VM per mod, story mode only. No package manager, external dependencies, network or unrestricted filesystem. All keys lowerCamelCase. Authoritative public host values are illustrative design targets until validated. SDK and public repo never depend on private project files. All examples should be original.


## Compiler rules

The [numeric argument ranges](argument-ranges.json) map operation names to scalar parameter names and inclusive lower and upper bounds. Use a null upper bound for a parameter with only a numeric minimum. Only numeric parameters can have ranges. Integer parameters require exact integer bounds. Every range has an offline boundary probe in both interpreters. Keep the range and the runtime validator in sync. A missing range makes no claim about valid values.

A named profile can narrow a range for one operation without changing the general catalog. [Pursuit v1](pursuit-v1.json) uses its own `ranges` map in the same format for `Player.limitWanted.maximum`. The filtered reference, Lua checker and editor context use the inclusive bounds 0 through 6. The current maximum can further restrict a call at runtime. Use `python3 tools/sdk.py show Player.limitWanted --profile pursuit-v1` to inspect the effective contract.

The only generic is `Task<T>`. The three Task inspection functions bind T to the originating request result. The type registry also supports named callbacks with a `params` object and no return value, and the one built-in `Json` definition. Use a single status for this proposal. Changes to graduation levels need a reviewed host profile.

Run `python3 tools/build.py` after source edits and `python3 tools/check.py` before review. Validate aliases, units and rollback semantics in review. The type checker cannot infer those properties.
