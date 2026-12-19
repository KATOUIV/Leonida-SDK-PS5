-- Pursuit v1. Hold L1 + R1 and tap Triangle to cap new stars or Circle to clear.
local L = require("@leonida/sdk")
if not L.SDK.supports("Player.limitWanted") or not L.SDK.supports("Player.clearPursuit") then return end

local ink = L.Color.hex("#101B2B")
local panel = L.Color.hex("#18273D")
local dim = L.Color.hex("#344560")
local muted = L.Color.hex("#ADBED7")
local paper = L.Color.hex("#F3F7FC")
local mint = L.Color.hex("#67F2D3")
local amber = L.Color.hex("#FFB465")
local job, action, cap, status
local notice, untilTime = "", 0

local function message(value, now)
    notice, untilTime = value, now + 1200
end

local function reset()
    if job then L.Task.cancel(job) end
    if cap then L.Lease.release(cap) end
    job, action, cap = nil, nil, nil
end

local function finish(now)
    if not job or L.Task.status(job) == "pending" then return end
    local result, err = L.Task.result(job)
    if err then message(err.code, now)
    elseif action == "CAP" then cap = result
    elseif result then message("CLEARED", now) end
    job, action = nil, nil
end

L.Events.onTick(function(tick)
    finish(tick.time)
    status = nil
    if cap and not L.Lease.active(cap) then cap = nil end
    if not L.SDK.has("graphics.draw") or not L.SDK.has("player.read") then
        reset()
        return
    end
    local state, err = L.Player.pursuit()
    if not err then status = state end
    if not L.SDK.has("player.wanted") or not L.SDK.has("input.read") or not L.Input.available() then
        reset()
        message("UNAVAILABLE", tick.time)
        return
    end
    if not (L.Input.held("l1") and L.Input.held("r1")) then return end
    local toggle, clear = L.Input.pressed("triangle"), L.Input.pressed("circle")
    if toggle == clear or job then return end
    notice, untilTime = "", 0
    if toggle and cap then
        L.Lease.release(cap)
        cap = nil
        message("RELEASED", tick.time)
        return
    end
    if not status then message("NO READING", tick.time) return end
    local operation = toggle and "CAP" or "CLEAR"
    local task, problem
    if toggle then task, problem = L.Player.limitWanted(0)
    else task, problem = L.Player.clearPursuit() end
    if problem then message(problem.code, tick.time)
    elseif task then job, action = task, operation end
end)

L.Events.onDraw(function(frame)
    if not L.SDK.has("graphics.draw") or not L.SDK.has("player.read") then return end
    local area = L.Graphics.safeArea()
    if not area or area.width < 468 or area.height < 210 then return end
    local x, y = area.x + area.width - 448, area.y + 20
    local function fill(dx, dy, width, height, radius, color)
        L.Draw.rect(L.Math.rect(x + dx, y + dy, width, height), color, radius)
    end
    local function label(text, dx, dy, size, color, align)
        L.Draw.text(text, L.Math.vec2(x + dx, y + dy), color, {size = size, align = align or "left"})
    end
    local active = cap and L.Lease.active(cap)
    local mode = active and "CAP ON" or "CAP OFF"
    if action then mode = action .. " PENDING"
    elseif frame.time < untilTime then mode = notice end
    fill(0, 0, 428, 170, 20, ink)
    fill(16, 54, 396, 68, 12, panel)
    label("TRUCE", 22, 14, 23, paper)
    label(mode, 406, 16, 18, active and mint or muted, "right")
    label("WANTED", 30, 66, 15, muted)
    label(status and tostring(status.level) or "--", 30, 83, 24, paper)
    label("LIMIT", 398, 66, 15, muted, "right")
    label(status and tostring(status.maximum) or "--", 398, 83, 24, mint, "right")
    for i = 1, 6 do
        local dx = 119 + (i - 1) * 33
        fill(dx, 75, 25, 20, 5, status and status.level >= i and amber or dim)
        fill(dx, 100, 25, 4, 2, status and status.maximum >= i and mint or dim)
    end
    label("L1 + R1", 22, 136, 16, paper)
    label("TRIANGLE   CAP", 125, 136, 16, muted)
    label("CIRCLE   CLEAR", 406, 136, 16, muted, "right")
end)

L.Events.onStop(reset)
