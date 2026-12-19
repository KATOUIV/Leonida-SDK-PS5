-- Clock v1. One press advances story time by one hour. No automatic retries.
local L = require("@leonida/sdk")
if not L.SDK.supports("World.advance") or not L.SDK.supports("World.clock") then return end

local paper = L.Color.hex("#FFF5DA")
local gold = L.Color.hex("#FFB34C")
local orange = L.Color.hex("#E97743")
local sky = L.Color.hex("#B5D9FA")
local rim = L.Color.hex("#40516B")
local muted = L.Color.hex("#A4B5CB")
local ink = L.Color.hex("#111C31")
local face = L.Color.hex("#1D2D47")
local point = L.Math.vec2
local task, current, message, untilTime
local inputReady = false

local function notice(text, now)
    message, untilTime = text, now + 1800
end

local function cancel()
    if task then L.Task.cancel(task) end
    task, current, message = nil, nil, nil
end

L.Events.onTick(function(tick)
    if task and L.Task.status(task) ~= "pending" then
        local done, problem = L.Task.result(task)
        task = nil
        if problem then notice(problem.code, tick.time)
        elseif done then notice("+1 HOUR", tick.time) end
    end
    if not L.SDK.has("world.read") or not L.SDK.has("graphics.draw") then
        cancel()
        return
    end
    local stamp, err = L.World.clock()
    current = not err and stamp or nil
    inputReady = L.SDK.has("input.read") and L.Input.available()
    if not current or task or not L.SDK.has("world.time") or not L.SDK.has("input.read") then return end
    -- Leave L1 + R1 + Down to Stopwatch, even if L2 is also held.
    if inputReady and not L.Input.held("r1") and L.Input.held("l1") and L.Input.held("l2")
        and L.Input.pressed("dpadDown") then
        local pending, problem = L.World.advance(3600)
        if problem then notice(problem.code, tick.time)
        else task, message = pending, nil end
    end
end)

L.Events.onDraw(function(frame)
    if not current or not L.SDK.has("graphics.draw") or not L.SDK.has("world.read") then return end
    local area = L.Graphics.safeArea()
    if not area or area.width < 478 or area.height < 210 then return end
    local x, y = area.x + 20, area.y + 20
    local cx, cy = x + 85, y + 85
    local center = point(cx, cy)
    local fraction = (current.hour * 60 + current.minute) / 1440
    local day = fraction >= 0.25 and fraction < 0.75
    local accent = day and gold or sky
    local function label(text, dx, dy, size, color, side)
        L.Draw.text(text, point(x + dx, y + dy), color, {size = size, align = side or "left"})
    end

    L.Draw.rect(L.Math.rect(x, y, 438, 170), ink, 22)
    L.Draw.circle(center, 66, face)
    L.Draw.arc(center, 54, 4, 172, rim, 4)
    L.Draw.arc(center, 54, 184, 172, gold, 4)
    for i = 0, 7 do
        local a = i * math.pi / 4
        L.Draw.circle(point(cx + 43 * math.cos(a), cy + 43 * math.sin(a)), 2, muted)
    end
    -- Midnight at the bottom, noon at the top. The central symbol is decorative.
    local a = (fraction * 2 + 0.5) * math.pi
    L.Draw.circle(point(cx + 54 * math.cos(a), cy + 54 * math.sin(a)), 7, accent)
    L.Draw.circle(center, 21, accent)
    if not day then L.Draw.circle(point(cx + 9, cy - 6), 18, face) end

    local state = "L1 + L2 + DOWN"
    if task then state = "PENDING"
    elseif not L.SDK.has("world.time") or not L.SDK.has("input.read") then state = "READ ONLY"
    elseif message and frame.time < untilTime then state = message
    elseif not inputReady then state = "INPUT PAUSED" end
    label("HOURGLASS", 172, 20, 17, muted)
    label(day and "DAY" or "NIGHT", 412, 20, 17, accent, "right")
    label(string.format("%02d:%02d:%02d", current.hour, current.minute, current.second), 170, 45, 43, paper)
    L.Draw.rect(L.Math.rect(x + 172, y + 111, 240, 2), rim, 1)
    label(state, 172, 126, 18, state == "CONFLICT" and orange or accent)
end)

L.Events.onStop(cancel)
