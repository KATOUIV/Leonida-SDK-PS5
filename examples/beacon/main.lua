-- Notices v1. Hold R1 and tap R3 to start, then tap R3 again to finish.
local L = require("@leonida/sdk")
if not (L.SDK.supports("HUD.notify") and L.SDK.supports("HUD.prompt")
    and L.SDK.supports("HUD.updatePrompt")) then return end

local prompt, creating, editing, notice, started
local ready = "R1 + R3   Start a practice run"
local running = "R1 + R3   Finish this run"

local function result(task)
    if not task then return nil end
    if L.Task.status(task) == "pending" then return task end
    local value, problem = L.Task.result(task)
    if problem then L.Debug.warn(problem.code) end
    return nil, value
end

local function clear()
    if prompt then L.Lease.release(prompt) end
    if creating then L.Task.cancel(creating) end
    if editing then L.Task.cancel(editing) end
    if notice then L.Task.cancel(notice) end
    prompt, creating, editing, notice, started = nil, nil, nil, nil, nil
end

L.Events.onTick(function(tick)
    if creating then creating, prompt = result(creating) end
    if editing then
        local updated
        editing, updated = result(editing)
        if not editing and not updated then clear() end
    end
    notice = result(notice)
    if prompt and not L.Lease.active(prompt) then clear() end
    if not L.SDK.has("hud.notify") or not L.SDK.has("graphics.draw")
        or not L.SDK.has("input.read") or not L.Input.available() then
        clear()
        return
    end
    if not prompt then
        if not creating then
            local problem
            creating, problem = L.HUD.prompt(ready)
            if problem then L.Debug.warn(problem.code) end
        end
        return
    end
    if editing or notice or L.Input.held("l1") or not L.Input.held("r1") or not L.Input.pressed("r3") then return end

    local problem
    if not started then
        editing, problem = L.HUD.updatePrompt(prompt, running)
        if editing then
            started = tick.time
            notice, problem = L.HUD.notify("Practice run started", "info", 1200)
        end
    else
        local seconds = (tick.time - started) / 1000
        editing, problem = L.HUD.updatePrompt(prompt, ready)
        if editing then
            started = nil
            notice, problem = L.HUD.notify(string.format("Finished in %.2f seconds", seconds), "success", 3000)
        end
    end
    if problem then L.Debug.warn(problem.code) end
end)

L.Events.onStop(clear)
