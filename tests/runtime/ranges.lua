-- One isolated instance per endpoint so tasks, clocks and draw state cannot overlap.
return function(new, cases)
    local unpackValues = table.unpack or unpack
    local black = {r=0,g=0,b=0,a=255}
    local function noop() end
    local probes = {
        ["Color.rgba"] = {"tick", {0,0,0,255}},
        ["Color.withAlpha"] = {"tick", {black,255}},
        ["Color.lerp"] = {"tick", {black,black,0}},
        ["Draw.layer"] = {"draw", {0}},
        ["Draw.button"] = {"draw", {"cross", {x=500,y=500}, 32}},
        ["Draw.blip"] = {"draw", {"blip.1160", {x=500,y=500}, 32}},
        ["Draw.opacity"] = {"draw", {1}},
        ["Input.repeatPressed"] = {"tick", {"cross",350,90}},
        ["Input.stick"] = {"tick", {"left",0.15}},
        ["Math.rect"] = {"tick", {0,0,10,10}},
        ["Timer.after"] = {"tick", {1,noop}},
        ["Timer.every"] = {"tick", {1,noop}},
        ["World.slowMotion"] = {"tick", {1}},
    }
    assert(#cases>0)
    for _,case in ipairs(cases) do
        local probe = assert(probes[case.name],case.name)
        local runtime = new({"graphics.draw","input.read","world.time"})
        local called,code = false,nil
        assert(runtime.start(function(L)
            local module,method = string.match(case.name,"^(%w+)%.(%w+)$")
            local operation = assert(L[module][method])
            local register = probe[1]=="draw" and L.Events.onDraw or L.Events.onTick
            register(function()
                local args = {}
                for i,item in ipairs(probe[2]) do args[i]=item end
                args[case.slot] = case.value
                local _,err = operation(unpackValues(args))
                called,code = true,err and err.code
            end)
        end))
        runtime.tick(0,{player={id="driver",health=100},input={buttons={}}})
        if probe[1]=="draw" then runtime.draw(0,1280,720) end
        local label = case.name.." argument "..case.slot.." = "..case.value
        assert(called and runtime.state=="running",label.." callback failed")
        if case.valid then assert(code==nil,label.." rejected with "..tostring(code))
        else assert(code=="INVALID_ARGUMENT",label.." got "..tostring(code)) end
        runtime.stop("manual")
    end
end
