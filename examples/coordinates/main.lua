-- Toggle the position HUD with L1 + D-pad Up. The game still receives the buttons.
local L = require("@leonida/sdk")
local bg = L.Color.rgba(12,21,33,224)
local ink = L.Color.rgba(88,229,189)
local visible, line = true, nil

L.Events.onTick(function()
    line = nil
    if L.SDK.has("input.read") and L.Input.held("l1") and L.Input.pressed("dpadUp") then
        visible = not visible
    end
    if not visible or not L.SDK.has("player.read") then return end
    local p = L.Player.position()
    if p then line = string.format("X %.1f   Y %.1f   Z %.1f", p.x, p.y, p.z) end
end)

L.Events.onDraw(function()
    if not line or not L.SDK.has("graphics.draw") then return end
    local area = L.Graphics.safeArea()
    if not area or area.width < 516 or area.height < 56 then return end
    L.Draw.rect(L.Math.rect(area.x, area.y, 516, 56), bg, 10)
    L.Draw.text(line, L.Math.vec2(area.x+16, area.y+11), ink, {size=24})
end)
