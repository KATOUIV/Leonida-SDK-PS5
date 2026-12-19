-- Hold L1 + R1 and tap D-pad Right to toggle, Down to clear.
-- Shared input means the game still receives the buttons.
local L = require("@leonida/sdk")
local drawPanel = require("./scripts/panel")

local elapsed = 0
local running = false
local connected = false

L.Events.onTick(function(tick)
    -- Count the interval before applying the button edge at its end.
    -- The first tick after suspension has zero delta.
    if running then elapsed = elapsed + tick.delta end
    connected = L.SDK.has("input.read") == true and L.Input.available() == true
    if not connected or not L.SDK.has("graphics.draw") then
        running = false
        return
    end

    if not (L.Input.held("l1") and L.Input.held("r1")) then return end
    if L.Input.pressed("dpadDown") then
        running, elapsed = false, 0
        L.Debug.log("Reset 0.00 s")
    elseif L.Input.pressed("dpadRight") then
        running = not running
        L.Debug.log(string.format("%s %.2f s", running and "Running" or "Paused", elapsed))
    end
end)

L.Events.onDraw(function()
    if not L.SDK.has("graphics.draw") then return end
    drawPanel(elapsed, running, connected)
end)
