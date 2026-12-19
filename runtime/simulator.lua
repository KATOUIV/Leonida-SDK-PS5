-- Deterministic runner for reviewed source. The surrounding CLI is not a security boundary.
local function quote(s)
    assert(utf8.len(s),"invalid UTF-8 output")
    return '"'..s:gsub('[%z\1-\31\\"]',function(c)
        return string.format("\\u%04x",string.byte(c))
    end)..'"'
end

local function numberText(n)
    assert(n==n and math.abs(n)<math.huge,"non-finite trace")
    return string.format("%.17g",n)
end

local function json(value,mode,depth)
    assert(depth<40,"trace nesting limit")
    if type(value)=="string" then return quote(value) end
    if type(value)=="boolean" then return tostring(value) end
    if type(value)=="number" then return numberText(value) end
    assert(type(value)=="table","unsupported trace value")
    local array=mode=="array" or mode=="frames" or (mode~="object" and #value>0)
    local result={}
    if array then
        for i,v in ipairs(value) do result[i]=json(v,mode=="frames" and "frame" or nil,depth+1) end
        return "["..table.concat(result,",").."]"
    end
    local keys={}
    for k in pairs(value) do
        assert(type(k)=="string","trace expects a list or string-keyed object")
        keys[#keys+1]=k
    end
    table.sort(keys)
    for _,k in ipairs(keys) do
        local shape=nil
        if depth==0 and k=="frames" then shape="frames"
        elseif depth==0 and (k=="events" or k=="supported" or k=="routing") then shape="array"
        elseif depth==0 and k=="store" then shape="object"
        elseif mode=="frame" and k=="commands" then shape="array"
        elseif mode=="frame" and k=="map" then shape="map"
        elseif mode=="map" and k=="blips" then shape="array"
        elseif depth==4 and k=="permissions" then shape="array" end
        result[#result+1]=quote(k)..":"..json(value[k],shape,depth+1)
    end
    return "{"..table.concat(result,",").."}"
end

return function(create,installers,config,factories,fixture,entry)
    local trace={id=config.id,language=config.language,events={},frames={},supported={},store=config.store}
    -- Session replays use catalog arbitration computed outside this interpreter.
    -- A reservation made during a tick cannot mask another reader until the next tick.
    local plan,held,row=config.sessionPlan,false,nil
    if plan then
        trace.routing={}
        config.focusRoute=function(mode)
            if mode==0 then
                local previous=held
                held=false
                return previous
            elseif mode==2 then
                return held and row.before and not row.masked
            end
            if mode~=1 or not row then return false end
            if held or row.masked or row.busy or not row.connected then
                row.denied=row.denied+1
                return false
            end
            held=true
            row.accepted=row.accepted+1
            return true
        end
    end
    local generation=0
    config.emit=function(event)
        event.generation=generation
        trace.events[#trace.events+1]=event
    end
    local R
    local showMap=false
    for _,permission in ipairs(config.manifest.permissions) do
        if permission=="blip.write" then showMap=true end
    end
    local function start(now)
        generation=generation+1
        config.catalogGeneration=generation
        R=create(config,installers)
        -- Record positive reads only after phase, permission and routing checks.
        local input=plan and R.L.Input
        if input then
            for _,method in ipairs({"pressed","released","repeatPressed","held"}) do
                local read=input[method]
                if read then
                    input[method]=function(...)
                        local value,err=read(...)
                        if value==true and row then
                            local button=...
                            local methods=row.buttons[button] or {}
                            methods[method]=true
                            row.buttons[button]=methods
                        end
                        return value,err
                    end
                end
            end
        end
        local names={}
        for name in pairs(R.supported) do names[#names+1]=name end
        table.sort(names)
        trace.supported=names
        R.start(entry(R,factories),now)
    end
    for _,step in ipairs(fixture.steps) do
        local op=step.op
        local now=step.time or (R and R.time) or 0
        if op=="start" then start(now)
        elseif op=="tick" then
            if plan then
                local index=#trace.routing+1
                local flag=string.sub(plan,index,index)
                assert(flag=="0" or flag=="1" or flag=="2","invalid session plan")
                local input=step.snapshot.input
                local connected=type(input)~="table" or input.available~=false
                if not connected then held=false end
                row={before=held,connected=connected,masked=flag=="2",busy=flag=="1",accepted=0,denied=0,buttons={}}
                trace.routing[index]=row
                step.snapshot.focusTaken=row.masked
            end
            R.tick(now,step.snapshot)
            if plan then
                row.after=held
                row.generation,row.sequence=generation,R.sequence
            end
        elseif op=="draw" then
            -- A suspended draw skips all hooks. Start every attempt at zero.
            local stats={charged=0,culled=0,glyphs=0,points=0,measurements=0,
                         rejectedCalls=0,rejectedCommands=0}
            R.drawStats=stats
            local commands=R.draw(now,step.width,step.height)
            R.drawStats=nil
            trace.frames[#trace.frames+1]={time=now,generation=generation,width=step.width,
                height=step.height,commands=R.copy(commands),hud=stats,
                map=showMap and R.mapSnapshot and R.mapSnapshot() or nil}
            if plan then
                local index=#trace.frames
                trace.frames[index].reservedBeforeHud=held
                if string.sub(config.sessionDrops,index,index)=="1" then held=false end
            end
        else
            R.time=now
            if op=="reload" or op=="suspend" or op=="resume" then row=nil end
            if op=="reload" then
                R.stop("reload")
                start(now)
            elseif op=="suspend" then R.suspend()
            elseif op=="resume" then R.resume()
            elseif op=="grants" then
                config.grants=step.grants
                R.setGrants(step.grants)
            elseif op=="stop" then R.stop(step.reason) end
        end
    end
    trace.state=R.state
    if plan then trace.reservedAtStop=held end
    print(json(trace,"object",0))
end
