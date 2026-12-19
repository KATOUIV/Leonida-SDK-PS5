-- Symbols v1. The host resolves these names using the current game's UI.
local L = require("@leonida/sdk")
local buttons: {L.PadButton} = {"cross","circle","square","triangle","touchpad",
    "dpadLeft","dpadUp","dpadRight","dpadDown","l3","l1","r1","l2","r2","r3"}
local icons = {"blip.1160","blip.0507","blip.0294","blip.0356","blip.1555",
    "blip.0001","blip.0042","blip.0104","blip.0466","blip.0037"}
local dark = assert((L.Color.hex("#0B1527F8")))
local mint = assert((L.Color.hex("#70F3D1")))
local white = assert((L.Color.hex("#F6FAFF")))
L.Events.onDraw(function()
    if not L.SDK.has("graphics.draw") then return end
    local area = L.Graphics.safeArea()
    if not area or area.width < 724 or area.height < 714 then return end
    local x = area.x + (area.width - 700) / 2
    local y = area.y + (area.height - 694) / 2
    L.Draw.rect({x=x,y=y,width=700,height=694},dark,22)
    L.Draw.text("CONTROLLER", {x=x+40,y=y+25},mint,{size=25})
    L.Draw.text("MAP ICONS", {x=x+40,y=y+410},mint,{size=25})
    L.Draw.rect({x=x+40,y=y+390,width=620,height=2},mint)
    for i, button in ipairs(buttons) do
        assert(type(button)=="string")
        local cx, cy = x+94+(i-1)%5*128, y+109+math.floor((i-1)/5)*106
        L.Draw.button(button,{x=cx,y=cy},56)
        L.Draw.text(button,{x=cx,y=cy+33},white,{size=18,align="center"})
    end
    for i, sprite in ipairs(icons) do
        assert(type(sprite)=="string")
        local cx, cy = x+94+(i-1)%5*128, y+492+math.floor((i-1)/5)*106
        L.Draw.blip(sprite,{x=cx,y=cy},52)
        L.Draw.text(sprite,{x=cx,y=cy+33},white,{size=18,align="center"})
    end
end)
