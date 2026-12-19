# Loops, timers and frame callbacks

A script can keep state between callbacks in Lua 5.4 and Luau. Use finite `for`, `while` or `repeat` loops for a small amount of work. Return control on every callback. A busy `while true do` loop can exhaust the host's execution budget. Avoid waiting inside callbacks or assuming a thread, sleep function or coroutine library is available.

| Goal | API | Timing |
| --- | --- | --- |
| Read buttons or process one batch | `Events.onTick` | One input snapshot per update. `tick.delta` is in seconds. |
| Paint the current state | `Events.onDraw` | One draw callback per offered frame. No gameplay changes here. |
| Run a recurring job | `Timer.every(ms, fn)` | 1–86,400,000 ms. A late tick dispatches once. |
| Defer a job | `Timer.after(ms, fn)` | 0–86,400,000 ms. Zero schedules a future timer pass. |
| Stop a timer or listener | `Events.off(token)` | Returns false if already removed. |
| Check a queued action | `Task.status` and `Task.result` | Check on the next ticks. Never spin until the result arrives. |

**Time units matter.** `tick.time` and `Timer.now()` use milliseconds. The first tick after resume has zero delta. Timers use active time and pause during suspension. The host can deliver ticks less often than requested. The proposed limits are 32 timers and 64 subscriptions per instance, including timers.

## A repeating job that stops itself

```lua
local L = require("@leonida/sdk")
local count = 0
local timer, problem
timer, problem = L.Timer.every(250, function()
    count = count + 1
    if count == 3 then L.Events.off(timer) end
end)
if problem then L.Debug.warn(problem.code) end
```

## Split a finite loop over updates

Keep the next index outside the callback. This example handles at most eight entries per tick. Replace the addition with bounded local work. For a changing list, decide how you handle insertions or removals between ticks.

```lua
local L = require("@leonida/sdk")
local cursor, sum = 1, 0
local token, problem
token, problem = L.Events.onTick(function()
    local last = math.min(cursor + 7, 42)
    for i = cursor, last do sum = sum + i end
    cursor = last + 1
    if cursor > 42 then
        L.Events.off(token)
        L.Debug.log(tostring(sum))
    end
end)
if problem then L.Debug.warn(problem.code) end
```

The result is 903 after six updates. [Regression test](../../tests/runtime/loops.lua) checks the batch sum, delayed updates, one-shot and periodic timers, cancellation, pause and stop. [Studio](../../examples/studio/main.luau) separates button handling from drawing. [Beacon](../../examples/beacon/main.lua) collects task results without blocking.
