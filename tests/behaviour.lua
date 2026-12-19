-- Contract probes for the three checked-in examples. Test doubles only.
-- A trusted test driver inserts the three example bodies as functions.
local function probe(run, scenario)
    local callbacks, messages = {}, {}
    local L = {
        Events = {
            onStart = function(f) callbacks.start = f end,
            onTick = function(f) callbacks.tick = f end,
            onDraw = function(f) callbacks.draw = f end,
            onStop = function(f) callbacks.stop = f end
        },
        SDK = {has = function() return true end},
        Debug = {warn = function(s) messages[#messages+1]=s end, log = function(s) messages[#messages+1]=s end}
    }
    run(function(name)
        assert(name == "@leonida/sdk")
        return L
    end, L)
    scenario(L, callbacks, messages)
end

-- EXAMPLE_FUNCTIONS

probe(waypoint, function(L, callbacks, messages)
    local pin, requests, cancelled, state = nil, 0, 0, "pending"
    L.Input = {held = function() return true end, pressed = function() return true end}
    L.World = {waypoint = function() return pin end}
    L.Player = {teleportToWaypoint = function() requests = requests + 1 return {} end}
    L.Task = {
        status = function() return state end,
        result = function() return true end,
        cancel = function() cancelled = cancelled + 1 end
    }
    callbacks.tick()
    assert(requests == 0 and messages[1] == "Set a map waypoint first")
    pin = {x=2,y=3,z=4}
    callbacks.tick()
    callbacks.tick()
    assert(requests == 1)
    state = "succeeded"
    callbacks.tick()
    assert(messages[2] == "Arrived")
    callbacks.tick()
    callbacks.stop()
    assert(requests == 2 and cancelled == 1)
end)

probe(settings, function(L, callbacks, messages)
    local writes, ready = 0, false
    L.Storage = {
        get = function(key) assert(key == "starts") return ready and 8 or 7 end,
        set = function(key, value)
            assert(key == "starts" and value == 8)
            writes = writes + 1
            return {}
        end
    }
    L.Task = {result = function()
        if not ready then return nil, {code="NOT_READY"} end
        return true
    end}
    callbacks.start()
    callbacks.tick()
    callbacks.tick()
    assert(writes == 1 and #messages == 0)
    ready = true
    callbacks.tick()
    assert(messages[1] == "Counter committed 8" and writes == 1)
end)

probe(settings, function(L, callbacks)
    L.SDK.has = function() return false end
    callbacks.start()
    callbacks.tick() -- deliberately no storage module
end)

-- SPEED_PROBE
print("Trusted example probes passed")
