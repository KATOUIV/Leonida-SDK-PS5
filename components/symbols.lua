-- Optional Canvas v5 source module. Draw at the center in reference points.
-- Cost is the maximum number of commands at the default transform.
local L = require("@leonida/sdk")
local S = {}
S.buttons = {"cross","circle","square","triangle","touchpad",
    "dpadLeft","dpadUp","dpadRight","dpadDown","l3","l1","r1","l2","r2","r3"}
S.icons = {"check","close","plus","minus","menu","play","pause","next","back","record",
    "pin","clock","person","warning","info"}
local cost = {
    cross=3, circle=3, square=3, triangle=2, touchpad=3,
    dpadLeft=2, dpadUp=2, dpadRight=2, dpadDown=2,
    l1=2, l2=2, l3=2, r1=2, r2=2, r3=2,
    check=1, close=2, plus=2, minus=1, menu=3, play=1, pause=2,
    next=2, back=2, record=2, pin=3, clock=3, person=2, warning=3, info=3
}
local caps = {l1="L1", l2="L2", l3="L3", r1="R1", r2="R2", r3="R3"}
local arrows = {
    dpadUp={0,-10, 9,5, -9,5}, dpadDown={0,10, -9,-5, 9,-5},
    dpadRight={10,0, -5,9, -5,-9}, dpadLeft={-10,0, 5,-9, 5,9}
}

function S.cost(name)
    return cost[name]
end

-- Returns true on submission, or false and a short error code.
function S.draw(name, x, y, size, ink, inset)
    local charge = cost[name]
    if type(charge) ~= "number" or type(name) ~= "string" or type(x) ~= "number" or type(y) ~= "number" or type(size) ~= "number"
        or not (math.abs(x) <= 16000 and math.abs(y) <= 16000 and size >= 20 and size <= 192) then
        return false, "INVALID_ARGUMENT"
    end
    if not L.SDK.supports("Draw.polygon") then return false, "UNSUPPORTED" end
    local usage, problem = L.Graphics.usage()
    if not usage then return false, problem and problem.code or "DENIED" end
    if usage.commands + charge > 72 or usage.points + 4 * charge > 4096
        or (caps[name] and usage.glyphs + 2 > 4096) then return false, "LIMIT" end

    local k = size / 40
    local failure = nil
    local function point(dx,dy)
        assert(type(dx) == "number" and type(dy) == "number")
        local value = L.Math.vec2(x + k * dx, y + k * dy)
        return assert(value)
    end
    local function box(dx,dy,w,h,r,c)
        assert(type(dx) == "number" and type(dy) == "number" and type(w) == "number" and type(h) == "number" and type(r) == "number")
        if failure then return end
        local _, err = L.Draw.rect({x=x+k*dx,y=y+k*dy,width=k*w,height=k*h}, c, k*r)
        if err then failure = err.code end
    end
    local function dot(dx,dy,r,c)
        assert(type(r) == "number")
        if failure then return end
        local _, err = L.Draw.circle(point(dx,dy), k*r, c)
        if err then failure = err.code end
    end
    local function shape(coords,c,stroke,closed)
        if failure then return end
        local pts = {}
        for i = 1, #coords, 2 do pts[#pts+1] = point(coords[i],coords[i+1]) end
        if type(stroke) == "number" then
            local _, err = L.Draw.polyline(pts,c,k*stroke,closed)
            if err then failure = err.code end
        else
            local _, err = L.Draw.polygon(pts,c)
            if err then failure = err.code end
        end
    end
    local function cross(c,r)
        assert(type(r) == "number")
        shape({-r,-r,r,r},c,4,false)
        shape({-r,r,r,-r},c,4,false)
    end
    local label = caps[name]
    if type(label) == "string" then
        if name == "l3" or name == "r3" then dot(0,0,19,ink)
        else box(-20,-14,40,28,(name == "l1" or name == "r1") and 7 or 13,ink) end
        if not failure then
            local _, err = L.Draw.text(label,point(0,-11),inset,{size=k*18,align="center"})
            if err then failure = err.code end
        end
    elseif arrows[name] then
        box(-18,-18,36,36,10,ink)
        shape(arrows[name],inset)
    elseif name == "touchpad" then
        box(-20,-14,40,28,5,ink)
        box(-17,-11,34,22,3,inset)
        box(-7,5,14,3,1,ink)
    elseif name == "cross" then
        dot(0,0,19,ink)
        cross(inset,9)
    elseif name == "circle" then
        dot(0,0,19,ink)
        dot(0,0,12,inset)
        dot(0,0,8,ink)
    elseif name == "square" then
        dot(0,0,19,ink)
        box(-10,-10,20,20,1,inset)
        box(-6,-6,12,12,0,ink)
    elseif name == "triangle" then
        dot(0,0,19,ink)
        shape({0,-11,11,8,-11,8},inset,3.5,true)
    elseif name == "check" then
        shape({-15,0,-5,10,15,-11},ink,5,false)
    elseif name == "close" then
        cross(ink,12)
    elseif name == "plus" or name == "minus" then
        box(-15,-2,30,4,2,ink)
        if name == "plus" then box(-2,-15,4,30,2,ink) end
    elseif name == "menu" then
        for i = -1, 1 do box(-16,9*i-2,32,4,2,ink) end
    elseif name == "play" then
        shape({-11,-16,16,0,-11,16},ink)
    elseif name == "pause" then
        box(-12,-15,8,30,2,ink)
        box(4,-15,8,30,2,ink)
    elseif name == "next" or name == "back" then
        local d = name == "next" and 1 or -1
        for i = -1, 1, 2 do
            local a = 7*i
            shape({a-6*d,-12,a+6*d,0,a-6*d,12},ink,4,false)
        end
    elseif name == "record" then
        dot(0,0,17,ink)
        dot(0,0,9,inset)
    elseif name == "pin" then
        shape({-12,0,12,0,0,19},ink)
        dot(0,-5,13,ink)
        dot(0,-5,6,inset)
    elseif name == "clock" then
        dot(0,0,18,ink)
        dot(0,0,14,inset)
        shape({0,-10,0,0,8,5},ink,3,false)
    elseif name == "person" then
        dot(0,-9,8,ink)
        box(-15,2,30,14,7,ink)
    elseif name == "warning" then
        shape({0,-18,19,15,-19,15},ink)
        box(-2,-6,4,11,2,inset)
        dot(0,10,2,inset)
    elseif name == "info" then
        dot(0,0,18,ink)
        dot(0,-8,2.5,inset)
        box(-2,-2,4,13,2,inset)
    end
    if failure then return false, failure end
    return true, "OK"
end

return S
