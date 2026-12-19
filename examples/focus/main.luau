-- L1 + R1 + D-pad Left. A second press releases the effect early.
local L = require("@leonida/sdk")
local background = assert((L.Color.rgba(12,21,33,224)))
local accent = assert((L.Color.rgba(255,198,85)))
local request: L.Task<L.Lease>?
local lease: L.Lease?
local deadline: number = 0

local function release()
    if request then L.Task.cancel(request) end
    if lease then L.Lease.release(lease) end
    request, lease = nil, nil
end

L.Events.onTick(function(tick)
    if request and L.Task.status(request) ~= "pending" then
        local value, err = L.Task.result(request)
        request = nil
        if err then L.Debug.warn(err.code)
        elseif value then
            lease = value
            deadline = tick.time + 4000
        end
    end
    if not L.SDK.has("world.time") or not L.SDK.has("input.read") then
        release()
        return
    end
    if lease and (tick.time >= deadline or not L.Lease.active(lease)) then release() end
    if L.Input.held("l1") and L.Input.held("r1") and L.Input.pressed("dpadLeft") then
        if request or lease then
            release()
        else
            local job, err = L.World.slowMotion(0.5)
            if job then request = job elseif err then L.Debug.warn(err.code) end
        end
    end
end)

L.Events.onDraw(function(frame)
    if not lease or not L.SDK.has("graphics.draw") then return end
    local area = L.Graphics.safeArea()
    if not area or area.width < 260 or area.height < 66 then return end
    local remaining = L.Math.clamp((deadline - frame.time)/4000, 0, 1)
    local x = area.x + (area.width - 260)/2
    local y = area.y
    local panel = L.Math.rect(x,y,260,66)
    local label = L.Math.vec2(x+16,y+9)
    if not (remaining and panel and label) then return end
    L.Draw.rect(panel,background,12)
    L.Draw.text(string.format("FOCUS   %.1f s", remaining*4), label, accent, {size=24})
    if remaining > 0 then
        local bar = L.Math.rect(x+16,y+49,228*remaining,5)
        if bar then L.Draw.rect(bar,accent,2) end
    end
end)

L.Events.onStop(release)
