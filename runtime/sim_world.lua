-- Offline geometry and state only. The caller owns a world and can inspect it between ticks.
local function vec(x,y,z) return {x=x, y=y, z=z} end
local function plus(a,b) return vec(a.x+b.x,a.y+b.y,a.z+b.z) end
local function minus(a,b) return vec(a.x-b.x,a.y-b.y,a.z-b.z) end
local function scale(a,s) return vec(a.x*s,a.y*s,a.z*s) end
local function dot(a,b) return 1.0*a.x*b.x+1.0*a.y*b.y+1.0*a.z*b.z end
local function length(a) return math.sqrt(dot(a,a)) end
local function distance(a,b) return length(vec(1.0*a.x-b.x,1.0*a.y-b.y,1.0*a.z-b.z)) end
local function rotate(v,r)
    local x,y,z = math.rad(r.x),math.rad(r.y),math.rad(r.z)
    local u = math.cos(y)*v.x + math.sin(y)*v.z
    local w = math.cos(y)*v.z - math.sin(y)*v.x
    local t = math.cos(x)*v.y - math.sin(x)*w
    return vec(math.cos(z)*u-math.sin(z)*t, math.sin(z)*u+math.cos(z)*t, math.sin(x)*v.y+math.cos(x)*w)
end
local function heading(delta)
    if delta.x == 0 and delta.y == 0 then return 0 end
    return math.deg((math.atan2 or math.atan)(-delta.x,delta.y))
end
local function approach(from,to,step)
    local d = minus(to,from)
    local n = length(d)
    if n <= step or n == 0 then return to end
    return plus(from,scale(d,step/n))
end
local function occupied(v) return next(v.seats) ~= nil end
local function exitSeat(p)
    local car = p.vehicle
    if car and car.seats[p.seat] == p then
        car.seats[p.seat] = nil
        p.pose.position = plus(car.pose.position, rotate(vec(-2,0,0),car.pose.rotation))
    end
    p.vehicle,p.seat = nil,nil
end
local function seat(p,car,index)
    if not p.live or not car.live or index < 0 or index >= car.capacity or car.seats[index] then return false end
    exitSeat(p)
    car.seats[index],p.vehicle,p.seat = p,car,index
    return true
end
local function position(e)
    if e.vehicle then return e.vehicle.pose.position end
    return e.pose.position
end
local function motion(e)
    if e.vehicle then return e.vehicle.velocity end
    return e.velocity
end
local function create(w,kind,model,pose,owner)
    w.serial = w.serial + 1
    local e = {
        id=w.serial, live=true, kind=kind, model=model, owner=owner, pose=pose, alpha=255,
        velocity=vec(0,0,0), angular=vec(0,0,0), gravity=1, collision=true, scale=1
    }
    w.entities[e.id] = e
    if kind == "ped" then
        e.vitals = {health=100,maxHealth=100,armour=0,maxArmour=100,alive=true}
        e.outfit,e.inventory,e.clips = {},{},{}
        e.mass,e.radius = 75,0.4
    elseif kind == "vehicle" then
        e.condition={body=1,engine=1,fuel=1,driveable=true}
        e.seats,e.doors,e.style = {},{},{}
        e.capacity,e.family,e.mass,e.radius = 4,"car",1200,1.5
        e.gear,e.running,e.lights=0,false,"automatic"
        e.paint={primary={r=180,g=180,b=180,a=255},secondary={r=60,g=60,b=60,a=255},gloss=0.5}
    else
        e.radius,e.dynamic = 0.5,false
    end
    return e
end
local function retire(w,e)
    if not e.live then return end
    if e.kind == "ped" then exitSeat(e) end
    if e.kind == "vehicle" then
        for i=0,e.capacity-1 do
            if e.seats[i] then exitSeat(e.seats[i]) end
        end
    end
    e.live,w.entities[e.id] = false,nil
end

local function pose(p,h) return {position=p,rotation=vec(0,0,h or 0)} end
local function near(n,a,b) return n >= a and n <= b end
local dayMs=86400000
local function clockMillis(t) return (3600*t.hour + 60*t.minute + t.second)*1000 end
local function clockTime(ms)
    local s=math.floor(ms/1000)%86400
    return {hour=math.floor(s/3600),minute=math.floor(s/60)%60,second=s%60}
end
-- Simulated clients sharing a host arbitrate one-shot writes too. No lease
-- survives a jump. A new token marks even a full day with the same clock face.
local clockWrites=setmetatable and setmetatable({},{__mode="k"}) or {}
local function nameValid(s)
    return #s <= 96 and s:match("^[%w_%.%-]+$") ~= nil
end
local function textValid(s,n)
    local count = utf8.len(s)
    return count and count > 0 and count <= n and not s:find("[%z\1-\31\127]")
        and not s:find("\194[\128-\159]")
end
local function names(t)
    local result = {}
    for key in pairs(t) do result[#result+1] = key end
    table.sort(result)
    return result
end
local function distinct(t,field,limit)
    if #t < 1 or #t > limit then return false end
    local got = {}
    for _,v in ipairs(t) do
        local k = field and v[field] or v
        if got[k] then return false end
        got[k]=true
    end
    return true
end
local catalogue = {
    {"vehicle","sim.car","Road car"},{"vehicle","sim.bike","Bike"},
    {"ped","sim.ped","Pedestrian"},{"object","sim.box","Box"},
    {"animation","sim.wave","Wave"},{"audio","sim.chime","Chime"},
    {"particle","sim.spark","Spark"},{"item","sim.tool","Tool"},
    {"item","sim.snack","Snack"},{"outfit","sim.jacket","Jacket"}
}

return function(R)
    if not R.config.simulated then return end
    local fail,copy = R.fail,R.copy
    local function invalid() return fail("INVALID_ARGUMENT","Invalid gameplay value or combination.") end
    local function stale() return fail("STALE_HANDLE","The target changed or is no longer available.") end
    local function busy() return fail("BUSY","The target is busy.") end
    local function denied() return fail("DENIED","Story rules prevent this change.") end
    local function foreign() return fail("NOT_OWNED","This mod does not control the target.") end
    local function missing() return fail("NOT_FOUND","The requested resource is absent.") end
    local function unsupported() return fail("UNSUPPORTED","Not available in the offline world.") end
    local function limit() return fail("LIMIT","Gameplay capacity exhausted.") end
    local function conflict() return fail("CONFLICT","The target state changed or is already controlled.") end
    local function unavailable() return fail("NOT_READY","Player or world unavailable.") end
    local limits = R.config.limits.gameplay
    local B = {reads={},commands={}}
    R.gameplay = B
    local w = {
        serial=0, entities={}, cars={}, groundZ=0, water=false, loaded=true, blocked=false,
        clockMs=dayMs/2, elapsedMs=0, now=0, scale=1, weather="clear", control=true,
        pursuit={level=0,maximum=5,active=false,searching=false},
        step=0, defaultView={pose=pose(vec(0,-5,2)),fov=60}
    }
    local assets={}
    if not R.config.catalog then R.config.catalog={} end
    for _,a in ipairs(R.config.motion and {} or catalogue) do
        local id = a[2]
        assets[id] = a[1]
        local exists = false
        for _,known in ipairs(R.config.catalog) do if known.id==id then exists = true end end
        if not exists then
            table.insert(R.config.catalog,{kind=a[1],id=id,label=a[3],tags={}})
        end
    end
    local types={vehicle="VehicleRef",ped="PedRef",object="ObjectRef"}
    local function ref(e,common)
        if not e or not e.live then return nil end
        local key = common and "EntityRef" or types[e.kind]
        if not e[key] then e[key] = R.handle(key,e) end
        return e[key]
    end
    local function resolve(h)
        return R.get(h,"EntityRef") or R.get(h,"PedRef") or R.get(h,"VehicleRef") or R.get(h,"ObjectRef")
    end
    local function read(name,f) B.reads[name] = f end
    local function inspect(name,f)
        read(name,function(h,...)
            local e=resolve(h)
            if not e or not e.live then return stale() end
            return f(e,...)
        end)
    end
    -- Claims use a host key for contention and a per-VM record for expiry and type checks.
    local claims,serial,owner = {},0,{}
    -- Keep gameplay observations stable through the current callback batch. Core releases
    -- ownership immediately. Restore the model before publishing the next snapshot.
    local pendingUndo,publishing = {},false
    local function flushUndo()
        local actions=pendingUndo
        pendingUndo={}
        for _,undo in ipairs(actions) do undo() end
    end
    local function claim(channel,key,target,install,ttl)
        serial=serial+1
        local data = {id=serial,channel=channel,target=target,expires=ttl and R.time+ttl}
        key = key or ("private."..R.config.id.."."..serial)
        local lease,err = R.lease("gameplay."..key,function()
            local function undo()
                if data.undo then data.undo() end
                claims[data.lease]=nil
            end
            if publishing and R.phase=="tick" and R.state=="running" then
                pendingUndo[#pendingUndo+1]=undo
            else
                undo()
            end
        end)
        if not lease then return nil,err end
        data.lease=lease
        claims[lease]=data
        data.undo=install(data)
        return lease,nil
    end
    local function count(channel)
        local n=0
        for _,c in pairs(claims) do if c.channel==channel then n=n+1 end end
        return n
    end
    local function releaseWhere(predicate)
        local list={}
        for _,c in pairs(claims) do if predicate(c) then list[#list+1]=c end end
        table.sort(list,function(a,b) return a.id>b.id end)
        for _,c in ipairs(list) do R.release(c.lease) end
    end
    local function property(target,key,value,ttl)
        local prefix = target==w and "world." or ("entity."..target.id..".")
        return claim(key,prefix..key,target,function()
            local old=target[key]
            target[key]=value
            return function()
                if target[key]==value then target[key]=old end
            end
        end,ttl)
    end
    local function vacate(e)
        if not e or not e.live then return end
        releaseWhere(function(c) return c.target==e or c.other==e end)
        retire(w,e)
    end
    local function spawn(kind,model,transform,owned)
        local e=create(w,kind,model,transform,owned and owner or nil)
        if model=="sim.bike" then e.family,e.capacity,e.mass,e.radius="motorcycle",2,160,0.8 end
        return e
    end
    local function publicPoint(p)
        return near(p.x,-100000,100000) and near(p.y,-100000,100000) and near(p.z,-10000,10000)
    end
    local function clear(p,r,except,extra)
        if w.blocked then return false end
        for _,e in pairs(w.entities) do
            if e~=except and e~=extra and not e.vehicle and e.collision and distance(position(e),p)<r+e.radius then return false end
        end
        return true
    end
    local function ready()
        return w.player and w.player.live and w.player.vitals.alive and w.control
    end
    local pursuitProfile=R.config.pursuit==true
    local function stars(value)
        return R.finite(value) and value%1==0 and value>=0 and value<=6
    end
    -- The profile treats each pair of star counts as a fresh observation.
    -- The full simulator also accepts incremental fixture patches.
    local function patchPursuit(spec)
        local q,p=w.pursuit,w.player
        local oldMaximum,oldRevision=q.maximum,q.revision
        local observed=type(spec)=="table" and stars(spec.wanted) and stars(spec.maxWanted)
        w.pursuitKnown=not pursuitProfile or observed
        if pursuitProfile then
            local data=type(spec)=="table" and spec or {}
            w.mission,w.ordinary=data.mission,data.ordinaryPursuit
            q.revision,q.incident=data.limitRevision,data.pursuitId
        elseif spec and spec.mission~=nil then
            w.mission=spec.mission
        end
        if spec and stars(spec.maxWanted) then q.maximum=spec.maxWanted end
        if p and p.wantedLimit~=nil and (not ready() or not w.pursuitKnown or
            w.mission~=false or q.maximum~=oldMaximum or q.revision~=oldRevision or
            (pursuitProfile and w.ordinary~=true)) then
            releaseWhere(function(c) return c.channel=="wantedLimit" and c.target==p end)
        end
        if not p or not spec or not w.pursuitKnown or not stars(spec.wanted) then return end
        -- A newly applied cap never clears existing stars. Lower observations
        -- can reduce them, but further increases must respect the active cap.
        local level=spec.wanted
        if p.wantedLimit~=nil then
            level=math.min(level,math.max(q.level,p.wantedLimit))
        elseif not pursuitProfile then
            level=math.min(level,q.maximum)
        end
        q.level,q.active,q.searching=level,level>0,false
    end
    local function valueOr(v,fallback) if v==nil then return fallback end return v end
    local function patch(s)
        local env=s.world or {}
        for _,k in ipairs({"groundZ","water","loaded","blocked"}) do if env[k]~=nil then w[k]=env[k] end end
        if env.waypoint~=nil then w.waypoint=env.waypoint and copy(env.waypoint) or nil end
        if env.weather then
            releaseWhere(function(c) return c.channel=="weather" end)
            w.weather=env.weather
        end
        if env.clockOverride~=nil then w.clockOverride=env.clockOverride end
        if env.clock then
            releaseWhere(function(c) return c.channel=="clock" end)
            local incoming=clockMillis(env.clock)
            -- Patches describe whole seconds. A matching observation is
            -- ordinary clock progression, not another writer.
            if incoming~=math.floor(w.clockMs/1000)*1000 then w.clockChange={} end
            w.clockMs=incoming
        end
        for _,key in ipairs(names(s.vehicles or {})) do
            local spec=s.vehicles[key]
            local car=w.cars[key]
            if not spec then
                vacate(car)
                w.cars[key]=nil
            else
                if not car then
                    car=spawn("vehicle",spec.model or "sim.car",pose(vec(0,0,1)))
                    w.cars[key]=car
                end
                if spec.position then car.pose.position=copy(spec.position) end
                if spec.heading then car.pose.rotation.z=spec.heading end
                if spec.speed then car.velocity=rotate(vec(0,spec.speed,0),car.pose.rotation) end
                for _,k in ipairs({"engine","body","fuel","driveable"}) do
                    if spec[k]~=nil then car.condition[k]=spec[k] end
                end
                car.running=valueOr(spec.running,car.running)
                car.gear=spec.gear or car.gear
            end
        end
        local spec=s.player
        if spec==false then
            vacate(w.player)
            w.player=nil
        elseif spec then
            local p=w.player
            if not p or (spec.id and spec.id~=p.external) then
                vacate(p)
                p=spawn("ped","sim.ped",pose(vec(0,0,1)))
                p.external=spec.id or "local"
                w.player,w.control=p,true
                w.pursuit={level=0,maximum=5,active=false,searching=false}
                w.mission=false
            end
            local rider=(R.config.hostProfile=="rider-v1" or R.config.rotation==true)
            if spec.vehicle~=nil or spec.seat~=nil or (rider and p.vehicle) then
                local car=spec.vehicle==nil and p.vehicle or w.cars[spec.vehicle]
                local index=spec.seat or 0
                if rider then
                    if car then car.capacity=16 end
                    index=spec.seat
                    if not R.finite(index) or index%1~=0 or index<0 or index>15 then index=nil end
                end
                if p.vehicle~=car or p.seat~=index then
                    exitSeat(p)
                    if car and index==nil then p.vehicle=car
                    elseif car then seat(p,car,index) end
                end
            end
            if spec.position then (p.vehicle or p).pose.position=copy(spec.position) end
            if spec.inventory then p.inventory=copy(spec.inventory) end
            if spec.heading then (p.vehicle or p).pose.rotation.z=spec.heading end
            if spec.control~=nil then w.control=spec.control==true end
            local v=p.vitals
            v.maxHealth=spec.maxHealth or v.maxHealth
            v.maxArmour=spec.maxArmour or v.maxArmour
            v.health=math.min(v.maxHealth,spec.health or v.health)
            v.armour=math.min(v.maxArmour,spec.armour or v.armour)
            if spec.damage and not p.protected then
                v.health=math.max(0,v.health-math.max(0,spec.damage))
            end
            if spec.ragdollMs and not p.upright then p.ragdoll=R.time+spec.ragdollMs end
            v.alive=v.health>0
        elseif (R.config.hostProfile=="rider-v1" or R.config.rotation==true) and w.player and w.player.vehicle then
            -- A missing observation cannot keep a previous driver's authority.
            local car=w.player.vehicle
            exitSeat(w.player)
            w.player.vehicle=car
        end
        patchPursuit(spec)
    end
    local storyProfile=R.config.hostProfile=="story-v1" or R.config.canvas==true
    local mapProfile=R.config.hostProfile~=nil and R.config.registry["Blip.place"]~=nil
    local function work(op,run,options)
        local opts=options or {}
        B.commands[op]=function(args)
            local p=w.player
            if storyProfile and op=="Player.heal" and args[1]~=nil then return unsupported() end
            -- Reject invalid scales before allocating a task, as the story adapter does.
            if op=="World.slowMotion" and not near(args[1],0.05,1) then return invalid() end
            if opts.player and not ready() then return unavailable() end
            local target=opts.target and resolve(args[1])
            if opts.target then
                if not target or not target.live then return stale() end
                if opts.target=="owned" and target.owner~=owner then return foreign() end
                if opts.target=="inventory" and target~=p and target.owner~=owner then return foreign() end
            end
            local job={op=op,p=p,e=target,args=args,start=R.time,timeoutMs=opts.timeout or 5000}
            if opts.prepare then
                local ok,err=opts.prepare(job,args)
                if not ok then return nil,err end
            end
            local function finish()
                if job.cleanup then job.cleanup() end
                job.cleanup=nil
            end
            job.cancel=finish
            job.poll=function()
                if opts.player and p~=w.player then return stale() end
                if opts.player and not ready() then return unavailable() end
                if target and not target.live then return stale() end
                if opts.lease then
                    job.claim=claims[args[1]]
                    if not job.claim or not R.active(args[1]) then return stale() end
                    if job.claim.channel~=opts.lease then return invalid() end
                end
                local value,err=run(job,args)
                if value~=nil then
                    finish()
                    local event={operation=op}
                    if job.position then event.position=copy(job.position) end
                    if job.effect then event.effect=copy(job.effect) end
                    local change=claims[value] or job.claim
                    if change then event.effectId=change.id end
                    R.emit("gameplay",event)
                end
                return value,err
            end
            return job
        end
    end

    read("Player.ped",function() return ref(w.player) end)
    read("Player.position",function() return w.player and position(w.player) end)
    read("Player.vehicle",function() return w.player and ref(w.player.vehicle) end)
    read("Player.seat",function() return w.player and w.player.seat end)
    read("Player.vitals",function() return w.player and w.player.vitals end)
    read("Player.hasControl",function() return not not ready() end)
    read("Player.pursuit",function()
        if not w.player or not w.pursuitKnown then return nil end
        if pursuitProfile then
            return {level=w.pursuit.level,maximum=w.player.wantedLimit or w.pursuit.maximum}
        end
        local state=copy(w.pursuit)
        state.maximum=w.player.wantedLimit or state.maximum
        return state
    end)
    local function heal(p,n,armour)
        if n and not near(n,1,100000) then return invalid() end
        local v=p.vitals
        if not v.alive then return unavailable() end
        if armour then
            if v.maxArmour==0 then return missing() end
            v.armour=math.min(v.maxArmour,v.armour+(n or v.maxArmour))
        else
            v.health=math.min(v.maxHealth,v.health+(n or v.maxHealth))
        end
        return true
    end
    local player={player=true}
    local owned={target="owned"}
    work("Player.heal",function(j,a) return heal(j.p,a[1]) end,player)
    work("Player.restoreArmour",function(j,a) return heal(j.p,a[1],true) end,player)
    work("Player.invincible",function(j) return property(j.p,"protected",true) end,player)
    work("Player.suppressRagdoll",function(j) return property(j.p,"upright",true) end,player)
    work("Player.restrict",function(j,a)
        if not distinct(a[1],nil,5) or not near(a[2],1,10000) then return invalid() end
        return property(j.p,"controls",a[1],a[2])
    end,player)
    -- Both actions depend on the same actor, story boundary and baseline.
    -- A temporary cap overlays the baseline. It never writes the observed maximum.
    local function checkPursuit(j,a)
        if w.mission==true or (pursuitProfile and w.ordinary==false) then return denied() end
        if w.mission~=false or not w.pursuitKnown or (pursuitProfile and w.ordinary~=true) then
            return unavailable()
        end
        if j.maximum and (j.maximum~=w.pursuit.maximum or j.revision~=w.pursuit.revision or
            (j.op=="Player.clearPursuit" and j.incident~=w.pursuit.incident)) then return conflict() end
        if j.op=="Player.limitWanted" then
            if not stars(a[1]) or a[1]>w.pursuit.maximum then return invalid() end
            if R.config.owners["gameplay.player.wantedLimit"] then return conflict() end
        end
        j.maximum,j.revision,j.incident=w.pursuit.maximum,w.pursuit.revision,w.pursuit.incident
        return true
    end
    local function commitPursuit(j,a)
        local ok,err=checkPursuit(j,a)
        if not ok then return nil,err end
        if j.op=="Player.clearPursuit" then
            w.pursuit.level,w.pursuit.active,w.pursuit.searching=0,false,false
            return true
        end
        return claim("wantedLimit","player.wantedLimit",j.p,function()
            j.p.wantedLimit=a[1]
            return function() j.p.wantedLimit=nil end
        end)
    end
    local pursuit={player=true,prepare=checkPursuit}
    work("Player.clearPursuit",commitPursuit,pursuit)
    work("Player.limitWanted",commitPursuit,pursuit)
    local function movePrepare(j,a)
        local marker=j.op=="Player.teleportToWaypoint"
        local dest=a[1] or w.waypoint
        if not dest then return missing() end
        if not publicPoint(dest) then return invalid() end
        j.goal,j.marker,j.car,j.seat=copy(dest),marker,j.p.vehicle,j.p.seat
        local opt=a[2] or {}
        j.timeoutMs=opt.timeoutMs or 2500
        if not near(j.timeoutMs,250,10000) then return invalid() end
        if j.car and (j.seat~=0 or opt.takeVehicle==false) then return denied() end
        if j.car then
            for index in pairs(j.car.seats) do if index~=0 then return denied() end end
        end
        if w.moving then return busy() end
        w.moving=j
        j.cleanup=function() w.moving=nil end
        return true
    end
    local function teleport(j,a)
        local p,t=j.p,j.goal
        if j.marker and (not w.waypoint or distance(w.waypoint,t)>0) then return conflict() end
        if p.vehicle~=j.car or p.seat~=j.seat then return conflict() end
        if j.car then
            for index in pairs(j.car.seats) do if index~=0 then return conflict() end end
        end
        if not w.loaded then return nil end
        if w.water or (not j.marker and math.abs(t.z-w.groundZ)>5) then return denied() end
        local mover=p.vehicle or p
        local goal=vec(t.x,t.y,w.groundZ+1)
        if not clear(goal,mover.radius,mover,p) then return denied() end
        mover.pose.position,mover.velocity=goal,vec(0,0,0)
        if a[2] and a[2].heading then mover.pose.rotation.z=a[2].heading%360 end
        if distance(position(p),goal)>0 then return conflict() end
        j.position=goal
        return true
    end
    work("Player.teleport",teleport,{player=true,prepare=movePrepare})
    work("Player.teleportToWaypoint",teleport,{player=true,prepare=movePrepare})
    local function enter(p,e,index)
        if not e or not e.live then return stale() end
        if e.owner~=owner then return foreign() end
        if not near(index,0,e.capacity-1) then return invalid() end
        if distance(position(p),position(e))>15 then return invalid() end
        if not seat(p,e,index) then return busy() end
        releaseWhere(function(c) return c.target==e and (c.channel=="frozen" or c.channel=="force" or c.channel=="gravity" or c.channel=="alpha") end)
        return p.vehicle==e and e.seats[index]==p
    end
    local function leave(p)
        if not p.vehicle then return unavailable() end
        if length(motion(p))>0.1 or not w.loaded or w.water or w.blocked then return busy() end
        exitSeat(p)
        return true
    end
    work("Player.enter",function(j,a) return enter(j.p,j.e,a[2] or 0) end,{player=true,target="owned"})
    work("Player.leaveVehicle",function(j)
        if j.car~=j.p.vehicle or j.seat~=j.p.seat then return stale() end
        return leave(j.p)
    end,{player=true,prepare=function(j) j.car,j.seat=j.p.vehicle,j.p.seat return true end})

    read("World.clock",function() return clockTime(w.clockMs) end)
    read("World.timeScale",function() return w.scale end)
    read("World.waypoint",function()
        if storyProfile and w.waypoint then return {x=w.waypoint.x,y=w.waypoint.y,z=0} end
        return w.waypoint
    end)
    local function rain(kind) return (kind=="rain" or kind=="storm") and 1 or 0 end
    read("World.weather",function()
        local blend=w.blend
        if blend then
            local f=(w.now-blend.start)/blend.ms
            return {current=w.weather,next=blend.dest,blend=f,rain=(1-f)*rain(w.weather)+f*rain(blend.dest)}
        end
        return {current=w.weather,blend=0,rain=rain(w.weather)}
    end)
    work("World.clockAt",function(_,a)
        local t=a[1]
        if not near(t.hour,0,23) or not near(t.minute,0,59) or not near(t.second,0,59) then return invalid() end
        return claim("clock","world.clock",w,function()
            local base,elapsed=w.clockMs,w.elapsedMs
            w.clockMs,w.frozen=clockMillis(t),a[2] or false
            return function()
                w.clockMs,w.frozen=(base+w.elapsedMs-elapsed)%dayMs,false
            end
        end)
    end)
    local function clockBusy()
        return w.frozen or w.clockOverride or R.config.owners["gameplay.world.clock"]
    end
    local function prepareAdvance(j,a)
        if not near(a[1],1,86400) then return invalid() end
        if clockBusy() then return conflict() end
        j.change,j.write=w.clockChange,clockWrites[R.config.owners]
        return true
    end
    work("World.advance",function(j,a)
        if clockBusy() or j.change~=w.clockChange or j.write~=clockWrites[R.config.owners] then
            return conflict()
        end
        local total=w.clockMs+1000*a[1]
        w.clockMs=total%dayMs
        clockWrites[R.config.owners]={}
        j.effect={seconds=a[1],days=math.floor(total/dayMs)}
        return true
    end,{player=R.config.advanceClock,prepare=prepareAdvance})
    work("World.slowMotion",function(_,a)
        return property(w,"scale",a[1])
    end)
    work("World.setWeather",function(_,a)
        local dest,ms=a[1],a[2] or 1000
        if not near(ms,0,60000) then return invalid() end
        if dest=="other" then return unsupported() end
        return claim("weather","world.weather",w,function()
            local previous=w.weather
            if ms==0 then w.weather=dest else w.blend={start=R.time,dest=dest,ms=ms} end
            return function() w.weather,w.blend=previous,nil end
        end)
    end)
    read("World.nearby",function(q)
        if not w.player then return unavailable() end
        if not publicPoint(q.origin) or not near(q.radius,0.1,150) or not near(q.limit or 32,1,limits.nearbyResults) or
            distance(q.origin,position(w.player))>150 then return invalid() end
        local found,result={},{}
        for _,e in pairs(w.entities) do
            local d=distance(position(e),q.origin)
            if d<=q.radius and (not q.kind or q.kind==e.kind) and (not q.ownedOnly or e.owner==owner) then
                found[#found+1]={entity=e,d=d}
            end
        end
        table.sort(found,function(a,b) return a.d<b.d or (a.d==b.d and a.entity.id<b.entity.id) end)
        for i=1,math.min(#found,q.limit or 32) do result[i]=ref(found[i].entity,true) end
        return result
    end)
    local reservations={spawn=0,probe=0}
    local function reserve(j,category,n)
        if reservations[category]>=n then return limit() end
        reservations[category]=reservations[category]+1
        j.cleanup=function() reservations[category]=reservations[category]-1 end
        return true
    end
    local function probe(j,a)
        if j.op=="World.ground" then
            j.timeoutMs=a[2] or 1500
            if not near(j.timeoutMs,100,5000) or not publicPoint(a[1]) then return invalid() end
        end
        return reserve(j,"probe",limits.activeProbes)
    end
    local function surface(p)
        return {point=vec(p.x,p.y,w.groundZ),normal=vec(0,0,1),water=w.water}
    end
    work("World.ground",function(_,a)
        if not w.loaded then return nil end
        if a[1].z<w.groundZ then return {} end
        return {hit=surface(a[1])}
    end,{prepare=probe})
    work("World.raycast",function(_,a)
        local q=a[1]
        if not publicPoint(q.target) or not publicPoint(q.origin) then return invalid() end
        local d=minus(q.target,q.origin)
        local len=length(d)
        if not near(len,0.01,200) then return invalid() end
        if not w.loaded then return unavailable() end
        local ignore=q.ignore and resolve(q.ignore)
        if q.ignore and (not ignore or not ignore.live) then return stale() end
        local result,best={},2
        if d.z~=0 and (not w.water or q.includeWater) then
            local t=(w.groundZ-q.origin.z)/d.z
            if near(t,0,1) then best=t result.hit=surface(plus(q.origin,scale(d,t))) end
        end
        local winner=math.huge
        for _,e in pairs(w.entities) do
            if e~=ignore and e.collision and not e.vehicle then
                local delta=minus(q.origin,position(e))
                local b=dot(delta,d)
                local disc=b*b-len*len*(dot(delta,delta)-e.radius*e.radius)
                if disc>=0 then
                    local t=(-b-math.sqrt(disc))/(len*len)
                    if near(t,0,1) and (t<best or (t==best and e.id<winner)) then
                        best,winner=t,e.id
                        local p=plus(q.origin,scale(d,t))
                        result.hit={point=p,normal=scale(minus(p,position(e)),1/e.radius),water=false,entity=ref(e,true)}
                    end
                end
            end
        end
        return result
    end,{prepare=probe})

    for module,kind in pairs({Ped="ped",Vehicle="vehicle",Object="object"}) do
        inspect(module..".entity",function(e)
            if mapProfile and (not ready() or e~=w.player.vehicle) then return stale() end
            return ref(e,true)
        end)
        inspect("Entity.as"..module,function(e)
            if e.kind==kind then return ref(e) end
            return nil
        end)
        work(module..".spawn",function(j,a)
            local s=a[1]
            local isObject=kind=="object"
            local where=isObject and s.pose.position or s.position
            if not nameValid(s.model) or not publicPoint(where) or distance(where,position(j.p))>150 then return invalid() end
            if assets[s.model]~=kind then return missing() end
            if not w.loaded then return nil end
            local n=0
            for _,e in pairs(w.entities) do if e.owner==owner and kind==e.kind then n=n+1 end end
            if n>=limits[kind.."s"] then return limit() end
            if w.water and not isObject then return denied() end
            local transform=s.pose or pose(vec(where.x,where.y,w.groundZ+1),(s.heading or 0)%360)
            local radius=isObject and 0.5 or kind=="ped" and 0.4 or s.model=="sim.bike" and 0.8 or 1.5
            if not clear(transform.position,radius) then return busy() end
            local e=spawn(kind,s.model,transform,true)
            if isObject and s.dynamic then e.dynamic,e.mass=true,10 end
            j.position=position(e)
            return ref(e)
        end,{player=true,timeout=12000,prepare=function(j) return reserve(j,"spawn",limits.activeSpawns) end})
    end
    read("Entity.exists",function(h) local e=resolve(h) return not not (e and e.live) end)
    inspect("Entity.same",function(e,h)
        local other=resolve(h)
        if not other or not other.live then return stale() end
        return e==other
    end)
    inspect("Entity.owned",function(e) return e.owner==owner end)
    inspect("Entity.kind",function(e) return e.kind end)
    inspect("Entity.model",function(e) if assets[e.model]==e.kind then return e.model end return nil end)
    inspect("Entity.pose",function(e) return (e.vehicle or e).pose end)
    inspect("Entity.forward",function(e) return rotate(vec(0,1,0),(e.vehicle or e).pose.rotation) end)
    inspect("Entity.bounds",function(e)
        local r=e.radius*e.scale
        return {minimum=vec(-r,-r,-r),maximum=vec(r,r,r)}
    end)
    inspect("Entity.offset",function(e,v)
        if math.max(math.abs(v.x),math.abs(v.y),math.abs(v.z))>1000 then return invalid() end
        return plus(position(e),rotate(v,(e.vehicle or e).pose.rotation))
    end)
    inspect("Entity.visible",function(e) return e.alpha>0 end)
    work("Entity.move",function(j,a)
        local e,d=j.e,a[2]
        if e.parent or e.vehicle or e.frozen or (e.seats and occupied(e)) then return busy() end
        if not publicPoint(d.position) or distance(position(j.p),d.position)>150 then return invalid() end
        if not clear(d.position,e.radius,e) then return busy() end
        e.pose=d
        j.position=d.position
        return true
    end,{target="owned",player=true})
    work("Entity.remove",function(j)
        if j.e.seats and occupied(j.e) then return busy() end
        vacate(j.e)
        return true
    end,owned)
    work("Entity.opacity",function(j,a)
        if not near(a[2],0,255) then return invalid() end
        if j.e.seats and occupied(j.e) then return denied() end
        return property(j.e,"alpha",a[2])
    end,owned)
    inspect("Ped.vitals",function(e) return e.vitals end)
    inspect("Ped.vehicle",function(e) return ref(e.vehicle) end)
    inspect("Ped.seat",function(e) return e.seat end)
    inspect("Ped.isRagdoll",function(e) return e.ragdoll~=nil and e.ragdoll>w.now end)
    inspect("Ped.outfit",function(e) return e.outfit end)
    work("Ped.heal",function(j,a) return heal(j.e,a[2]) end,owned)
    work("Ped.protect",function(j) return property(j.e,"protected",true) end,owned)
    work("Ped.dress",function(j,a)
        if #a[2]~=1 then return invalid() end
        local s=a[2][1]
        if not near(s.tint or 0,0,31) then return invalid() end
        if s.item~="sim.jacket" or s.slot~="torso" then return missing() end
        return property(j.e,"outfit",a[2])
    end,owned)
    work("Ped.ragdoll",function(j,a)
        if not near(a[2],100,5000) then return invalid() end
        if j.e.vehicle or j.e.upright then return busy() end
        j.e.ragdoll=R.time+a[2]
        return true
    end,owned)
    inspect("Object.dynamic",function(e) return e.dynamic end)
    inspect("Object.parent",function(e) return ref(e.parent,true) end)
    work("Object.collision",function(j,a)
        if a[2] and (j.e.scale~=1 or not clear(position(j.e),j.e.radius,j.e)) then return busy() end
        return property(j.e,"collision",a[2])
    end,owned)
    work("Object.scale",function(j,a)
        if not near(a[2],0.25,4) then return invalid() end
        if j.e.collision or j.e.dynamic then return unsupported() end
        return property(j.e,"scale",a[2])
    end,owned)
    inspect("Vehicle.speed",function(e) return length(e.velocity) end)
    inspect("Vehicle.class",function(e) return e.family end)
    inspect("Vehicle.condition",function(e) return e.condition end)
    inspect("Vehicle.seats",function(e)
        local seats={}
        for i=0,e.capacity-1 do seats[i+1]={index=i,occupant=ref(e.seats[i]),available=not e.seats[i]} end
        return seats
    end)
    inspect("Vehicle.driver",function(e) return ref(e.seats[0]) end)
    inspect("Vehicle.engineRunning",function(e) return e.running end)
    inspect("Vehicle.gear",function(e) return e.gear end)
    inspect("Vehicle.paint",function(e) return e.paint end)
    inspect("Vehicle.styles",function(_,slot)
        if not nameValid(slot) then return invalid() end
        if slot=="wheels" then return {"sim.classic","sim.sport"} end
        return {}
    end)
    work("Vehicle.repair",function(j)
        local e=j.e
        if (storyProfile or e.owner~=owner) and (w.player~=j.p or not j.p or j.p.vehicle~=e or e.seats[0]~=j.p) then return foreign() end
        local c=e.condition
        c.body,c.engine,c.driveable=1,1,true
        return c.body==1 and c.engine==1
    end,{target="read",prepare=function(j)
        if (storyProfile or j.e.owner~=owner) and (not j.p or j.e.seats[0]~=j.p) then return foreign() end
        return true
    end})
    work("Vehicle.refuel",function(j,a)
        local n=a[2] or 1
        if not near(n,0,1) then return invalid() end
        j.e.condition.fuel=math.max(j.e.condition.fuel,n)
        return true
    end,owned)
    work("Vehicle.upright",function(j)
        local e=j.e
        if occupied(e) or length(e.velocity)>0.1 or w.blocked or w.water then return busy() end
        e.pose.rotation.x,e.pose.rotation.y=0,0
        e.pose.position.z=w.groundZ+1
        return true
    end,owned)
    work("Vehicle.engine",function(j,a)
        if a[2] and j.e.condition.engine==0 then return unsupported() end
        return property(j.e,"running",a[2])
    end,owned)
    work("Vehicle.lights",function(j,a) return property(j.e,"lights",a[2]) end,owned)
    work("Vehicle.door",function(j,a)
        if not near(a[2],0,15) then return invalid() end
        if j.e.family~="car" or a[2]>=j.e.capacity then return unsupported() end
        return property(j.e,"door"..a[2],a[3])
    end,owned)
    work("Vehicle.paintBody",function(j,a)
        local paint=a[2]
        paint.secondary=paint.secondary or copy(paint.primary)
        paint.gloss=paint.gloss or j.e.paint.gloss
        if not near(paint.gloss,0,1) or paint.primary.a~=255 or paint.secondary.a~=255 then return invalid() end
        return property(j.e,"paint",paint)
    end,owned)
    work("Vehicle.customize",function(j,a)
        if not distinct(a[2],"slot",16) then return invalid() end
        for _,s in ipairs(a[2]) do
            if s.slot~="wheels" or (s.variant~="sim.classic" and s.variant~="sim.sport") then return missing() end
        end
        return property(j.e,"style",a[2])
    end,owned)

    -- Attachments form a shallow forest. The transform is recomputed from its root every step.
    local function followParent(e)
        if e.parent then
            local parent=followParent(e.parent)
            local a=e.attachment
            e.pose={position=plus(parent.position,rotate(a.offset,parent.rotation)),rotation=plus(parent.rotation,a.rotation)}
        end
        return (e.vehicle or e).pose
    end
    work("Entity.attach",function(j,a)
        local e,parent,at=j.e,resolve(a[2]),a[3]
        if not parent or not parent.live then return stale() end
        if parent.owner~=owner then return foreign() end
        if at.socket then return missing() end
        if length(at.offset)>10 then return invalid() end
        if e.parent or e.frozen or e.force then return conflict() end
        local depth=0
        local current=parent
        while current do
            if current==e then return conflict() end
            current=current.parent
            depth=depth+1
        end
        for _,child in pairs(w.entities) do
            local n,cursor=depth,child
            while cursor.parent do
                n=n+1
                cursor=cursor.parent
                if cursor==e and n>4 then return limit() end
            end
        end
        if depth>4 then return limit() end
        return claim("attachment","entity."..e.id..".parent",e,function(c)
            c.other=parent
            e.parent,e.attachment=parent,at
            e.velocity=vec(0,0,0)
            followParent(e)
            return function() e.parent,e.attachment=nil,nil end
        end)
    end,owned)
    inspect("Physics.motion",function(e)
        return {velocity=motion(e),angularVelocity=e.angular,grounded=position(e).z<=w.groundZ+1,submerged=w.water and 1 or 0}
    end)
    inspect("Physics.mass",function(e) return e.mass end)
    local function physical(name,fn)
        work("Physics."..name,function(j,a)
            local e=j.e
            if e.kind=="ped" or not e.mass then return unsupported() end
            if e.parent or (e.seats and occupied(e)) then return busy() end
            if e.frozen or (name=="freeze" and e.force) then return conflict() end
            return fn(e,a)
        end,owned)
    end
    physical("setVelocity",function(e,a)
        if length(a[2])>60 then return invalid() end
        e.velocity=a[2]
        return true
    end)
    physical("impulse",function(e,a)
        local impulse=a[3]=="localAxes" and rotate(a[2],e.pose.rotation) or a[2]
        local velocity=plus(e.velocity,scale(impulse,1/e.mass))
        if length(impulse)>10000 or length(impulse)>15*e.mass or length(velocity)>60 then return invalid() end
        e.velocity=velocity
        return true
    end)
    physical("force",function(e,a)
        local f=a[4]=="localAxes" and rotate(a[2],e.pose.rotation) or a[2]
        local n=length(f)
        if n>10000 or not near(a[3],1,3000) then return invalid() end
        return property(e,"force",{acceleration=scale(f,1/math.max(e.mass,n/20)),ends=R.time+a[3]},a[3])
    end)
    physical("freeze",function(e)
        return claim("frozen","entity."..e.id..".frozen",e,function()
            e.frozen,e.velocity=true,vec(0,0,0)
            return function() e.frozen=false end
        end)
    end)
    physical("gravity",function(e,a)
        if not near(a[2],0,2) then return invalid() end
        return property(e,"gravity",a[2])
    end)

    local function clip(e,s)
        local layer,rate=s.layer or "fullBody",s.rate or 1
        if not nameValid(s.clip) or not near(rate,0.25,2) or not near(s.blendMs or 200,0,2000) then return invalid() end
        if assets[s.clip]~="animation" then return missing() end
        if e.vehicle then return busy() end
        if layer=="face" then return unsupported() end
        if layer=="fullBody" and e.directive then return conflict() end
        return claim("clip","entity."..e.id..".body",e,function(c)
            c.start,c.layer=R.time,layer
            c.info={clip=s.clip,progress=0,rate=rate,looping=s.loop or false}
            e.clips[layer]=c
            return function() e.clips[layer]=nil end
        end)
    end
    inspect("Animation.current",function(e,layer)
        if R.config.motion then
            local player=R.snapshot.player
            if e~=w.player or e.vehicle or not ready() or not player then return nil end
            return R.config.motion(player.animation,layer)
        end
        local c=e.clips[layer]
        return c and c.info
    end)
    work("Animation.play",function(j,a) return clip(j.e,a[2]) end,owned)
    work("Animation.playLocal",function(j,a) return clip(j.p,a[1]) end,player)
    work("Animation.seek",function(j,a)
        local c=j.claim
        if c.target==w.player then return foreign() end
        if not near(a[2],0,1) then return invalid() end
        c.start=R.time-a[2]*1000/c.info.rate
        c.info.progress=a[2]
        return true
    end,{lease="clip"})

    -- Project and unproject the same vertical field of view. There is no depth buffer.
    local aspect=16/9
    R.hook("beforeDraw",function(frame) aspect=frame.width/frame.height end)
    local function view() return w.camera and w.camera.view or w.defaultView end
    local function axes(v)
        local r=v.pose.rotation
        return rotate(vec(1,0,0),r),rotate(vec(0,1,0),r),rotate(vec(0,0,1),r),math.tan(math.rad(v.fov/2))
    end
    read("Camera.view",view)
    read("Camera.project",function(point)
        if not publicPoint(point) then return invalid() end
        local v=view()
        local x,y,z,tan=axes(v)
        local rel=minus(point,v.pose.position)
        local depth=dot(rel,y)
        if depth<=0.01 then return nil end
        local u=0.5+dot(rel,x)/(2*depth*tan*aspect)
        local t=0.5-dot(rel,z)/(2*depth*tan)
        return {point={x=u,y=t},depth=depth,inside=near(u,0,1) and near(t,0,1)}
    end)
    read("Camera.ray",function(point)
        if not near(point.x,0,1) or not near(point.y,0,1) then return invalid() end
        local v=view()
        local x,y,z,tan=axes(v)
        local d=plus(y,plus(scale(x,(2*point.x-1)*tan*aspect),scale(z,(1-2*point.y)*tan)))
        return {origin=v.pose.position,direction=scale(d,1/length(d))}
    end)
    local function validView(v)
        local r=v.pose.rotation
        return publicPoint(v.pose.position) and near(v.fov,20,100) and
            math.max(math.abs(r.x),math.abs(r.y),math.abs(r.z))<=36000 and distance(v.pose.position,position(w.player))<=100
    end
    local function blendView(a,b,t)
        local function mix(x,y) return x+((y-x+180)%360-180)*t end
        local x,y=a.pose.rotation,b.pose.rotation
        return {fov=a.fov+(b.fov-a.fov)*t,pose={position=plus(scale(a.pose.position,1-t),scale(b.pose.position,t)),
            rotation=vec(mix(x.x,y.x),mix(x.y,y.y),mix(x.z,y.z))}}
    end
    local function fixed(c,v,ms)
        c.start=R.time
        c.keys={{view=c.view,timeMs=0},{view=v,timeMs=ms}}
        if ms==0 then c.view=v c.keys=nil end
    end
    local function scriptCamera(mode,configure)
        if w.blocked then return denied() end
        return claim("camera","camera",w.player,function(c)
            c.mode,c.start,c.view=mode,R.time,view()
            w.camera=c
            configure(c)
            return function() w.camera=nil end
        end)
    end
    work("Camera.activate",function(_,a)
        if not validView(a[1]) or not near(a[2] or 300,0,3000) then return invalid() end
        return scriptCamera("fixed",function(c) fixed(c,a[1],a[2] or 300) end)
    end,player)
    work("Camera.update",function(j,a)
        if j.claim.mode~="fixed" or not validView(a[2]) or not near(a[3] or 0,0,3000) then return invalid() end
        if w.blocked then return busy() end
        fixed(j.claim,a[2],a[3] or 0)
        return true
    end,{lease="camera",player=true})
    work("Camera.path",function(_,a)
        local keys=a[1]
        if not near(#keys,2,32) or keys[1].timeMs~=0 then return invalid() end
        for i,k in ipairs(keys) do
            if not validView(k.view) or k.timeMs>60000 or (i>1 and k.timeMs<=keys[i-1].timeMs) then return invalid() end
        end
        return scriptCamera("path",function(c) c.view,c.keys=keys[1].view,keys end)
    end,player)
    local function trackCamera(c)
        local e=c.other
        local off=rotate(c.offset,(e.vehicle or e).pose.rotation)
        local camPose=pose(plus(position(e),off),heading(scale(off,-1)))
        camPose.rotation.x=math.deg(math.asin(math.max(-1,math.min(1,-off.z/length(off)))))
        c.view={pose=camPose,fov=c.fov}
    end
    work("Camera.follow",function(j,a)
        if j.e.owner~=owner and j.e~=j.p then return foreign() end
        if not near(length(a[2]),0.5,25) or not near(a[3] or 60,20,100) then return invalid() end
        return scriptCamera("follow",function(c)
            c.other,c.offset,c.fov=j.e,a[2],a[3] or 60
            trackCamera(c)
        end)
    end,{target="read",player=true})
    local function cameras()
        local c=w.camera
        if not c then return end
        if c.mode=="follow" then trackCamera(c) end
        if c.keys then
            local ms=R.time-c.start
            local keys=c.keys
            if ms>=keys[#keys].timeMs then
                c.view,c.keys=keys[#keys].view,nil
                if c.mode=="path" then R.release(c.lease) end
            else
                for i=2,#keys do
                    local a,b=keys[i-1],keys[i]
                    if ms<=b.timeMs then
                        c.view=blendView(a.view,b.view,(ms-a.timeMs)/(b.timeMs-a.timeMs))
                        break
                    end
                end
            end
        end
        if w.blocked or not validView(c.view) then R.release(c.lease) end
    end

    -- The trace stands in for presentation. Each accepted effect has a lifetime and a channel.
    local windows={}
    local function admit(channel,n,span)
        local times=windows[channel] or {}
        windows[channel]=times
        while times[1] and times[1]<=R.time-span do table.remove(times,1) end
        if #times>=n then return false end
        times[#times+1]=R.time
        return true
    end
    local function effect(j,channel,payload,cap,target,key)
        if cap and count(channel)>=cap then return limit() end
        return claim(channel,key,target or w,function(c)
            c.payload=payload
            j.effect=payload
            return function()
                R.emit("effectEnded",{channel=channel,id=c.id})
            end
        end)
    end
    local function validStyle(s)
        if not textValid(s.label,48) or not near(s.scale or 1,0.5,2) then return invalid() end
        if mapProfile and (s.nearbyOnly or s.color.a~=255 or s.label:find("[^ -}]") or s.label:find("[<>]")) then
            return unsupported()
        end
        return true
    end
    local reservedBlips=0
    local function reserveBlip(j,a)
        if mapProfile and j.e and j.e~=w.player.vehicle then return stale() end
        if not j.e and not publicPoint(a[1]) then return invalid() end
        local ok,err=validStyle(a[2])
        if not ok then return nil,err end
        local used=reservedBlips
        for token,c in pairs(claims) do
            if c.channel=="blip" and R.active(token) then used=used+1 end
        end
        if used>=limits.blips then return limit() end
        reservedBlips=reservedBlips+1
        j.cleanup=function() reservedBlips=reservedBlips-1 end
        return true
    end
    work("Blip.place",function(j,a)
        return effect(j,"blip",{position=a[1],style=a[2]},limits.blips)
    end,{prepare=reserveBlip,player=mapProfile})
    work("Blip.track",function(j,a)
        return effect(j,"blip",{tracked=true,position=position(j.e),style=a[2]},limits.blips,j.e)
    end,{target="read",prepare=reserveBlip,player=mapProfile})
    local function prepareEdit(j,a)
        local c=claims[a[1]]
        if not c or not R.active(a[1]) then return stale() end
        if c.channel~="blip" then return invalid() end
        if c.edit then return busy() end
        if j.op=="Blip.move" then
            if c.payload.tracked then return unsupported() end
            if not publicPoint(a[2]) then return invalid() end
        else
            local ok,err=validStyle(a[2])
            if not ok then return nil,err end
        end
        c.edit=j
        j.cleanup=function() c.edit=nil end
        return true
    end
    local editOptions={lease="blip",player=mapProfile,prepare=mapProfile and prepareEdit or nil}
    work("Blip.move",function(j,a)
        if j.claim.payload.tracked then return unsupported() end
        if not publicPoint(a[2]) then return invalid() end
        j.claim.payload.position=a[2]
        j.position=a[2]
        return true
    end,editOptions)
    work("Blip.restyle",function(j,a)
        local ok,err=validStyle(a[2])
        if not ok then return nil,err end
        j.claim.payload.style,j.effect=a[2],a[2]
        return true
    end,editOptions)

    -- Trace-only, never exposed through L. A release from a tick callback can
    -- still have a deferred undo. Only show markers the VM still owns.
    function R.mapSnapshot()
        local map={blips={}}
        if R.state~="running" then return map end
        if w.player then map.player=copy(position(w.player)) end
        if w.waypoint then map.waypoint=copy(w.waypoint) end
        for token,c in pairs(claims) do
            if c.channel=="blip" and R.active(token) then
                local tracked=c.target~=w
                local style=copy(c.payload.style)
                style.scale=style.scale or 1
                style.nearbyOnly=style.nearbyOnly or false
                map.blips[#map.blips+1]={id=c.id,tracked=tracked,style=style,
                    position=copy(tracked and position(c.target) or c.payload.position)}
            end
        end
        table.sort(map.blips,function(a,b) return a.id<b.id end)
        return map
    end
    work("HUD.notify",function(j,a)
        if not textValid(a[1],160) or not near(a[3] or 3000,1000,8000) then return invalid() end
        if not admit("notices",3,10000) then return limit() end
        j.effect={message=a[1],tone=a[2] or "info",durationMs=a[3] or 3000}
        return true
    end)
    work("HUD.prompt",function(j,a)
        if not textValid(a[1],96) then return invalid() end
        return effect(j,"prompt",{message=a[1]},nil,w,"hud.prompt")
    end)
    work("HUD.updatePrompt",function(j,a)
        if not textValid(a[2],96) then return invalid() end
        if not admit("promptUpdates",4,1000) then return limit() end
        j.claim.payload.message=a[2]
        j.effect=j.claim.payload
        return true
    end,{lease="prompt"})
    work("HUD.hide",function(j,a)
        if not distinct(a[1],nil,3) then return invalid() end
        return effect(j,"hud",{hidden=a[1]},nil,w,"hud.visibility")
    end)
    local function cue(j,a)
        local flat=j.op=="Audio.play"
        local follows=j.op=="Audio.follow"
        local s=a[flat and 2 or 3] or {}
        if not nameValid(a[1]) or not near(s.volume or 0.7,0,1) or not near(s.pitch or 1,0.5,2)
            or not near(s.radius or 25,1,100) or (flat and s.radius) then return invalid() end
        if assets[a[1]]~="audio" then return missing() end
        local target,p
        if follows then
            target=resolve(a[2])
            if not target or not target.live then return stale() end
            if target~=j.p and target.owner~=owner then return foreign() end
            p=position(target)
        elseif not flat then p=a[2] end
        if p and distance(p,position(j.p))>100 then return invalid() end
        local payload={cue=a[1],position=p,volume=s.volume or 0.7,pitch=s.pitch or 1,radius=s.radius}
        if follows or j.op=="Audio.loopAt" then
            return effect(j,"audio",payload,limits.audioLoops,target)
        end
        if not admit("voices",limits.audioOneShots,1000) then return limit() end
        j.effect=payload
        return true
    end
    for _,op in ipairs({"play","playAt","loopAt","follow"}) do
        work("Audio."..op,cue,op~="play" and player or nil)
    end
    work("Audio.fade",function(j,a)
        local c=j.claim
        if not near(a[2],0,1) or not near(a[3],0,5000) then return invalid() end
        if c.fader and c.fader~=j then return busy() end
        if not j.from then
            c.fader,j.from,c.fading=j,c.payload.volume,true
            j.cleanup=function() c.fader,c.fading=nil,nil end
        end
        local t=a[3]==0 and 1 or math.min(1,(R.time-j.start)/a[3])
        c.payload.volume=j.from+(a[2]-j.from)*t
        if t<1 then return nil end
        j.effect=c.payload
        return true
    end,{lease="audio",timeout=6000})
    local function styleOK(style)
        return near(style.scale or 1,0.1,3) and near(style.intensity or 1,0,1)
    end
    local function particle(j,a)
        local attached=j.op=="Particle.attach"
        local s=a[attached and 4 or 3] or {}
        if not nameValid(a[1]) or not styleOK(s) then return invalid() end
        if assets[a[1]]~="particle" then return missing() end
        local target,at
        if attached then
            target=resolve(a[2])
            if not target or not target.live then return stale() end
            if target~=j.p and target.owner~=owner then return foreign() end
            if a[3].socket then return missing() end
            if length(a[3].offset)>10 then return invalid() end
            at=plus(position(target),rotate(a[3].offset,target.pose.rotation))
        else at=a[2].position end
        if distance(at,position(j.p))>100 then return invalid() end
        local payload={name=a[1],position=at,style=s}
        if attached then payload.attachment=a[3] else payload.rotation=a[2].rotation end
        if j.op=="Particle.burst" then
            if not admit("particles",limits.burstsPerSecond,1000) then return limit() end
            j.effect=payload
            return true
        end
        return effect(j,"particle",payload,limits.particleLoops,target)
    end
    for _,op in ipairs({"burst","loop","attach"}) do work("Particle."..op,particle,player) end
    work("Particle.update",function(j,a)
        if not styleOK(a[2]) then return invalid() end
        j.claim.payload.style,j.effect=a[2],a[2]
        return true
    end,{lease="particle"})

    local function checkItem(e)
        return e.owner==owner or e==w.player
    end
    local function itemInfo(e,id)
        local count=e.inventory[id] or 0
        local loaned=0
        for _,c in pairs(claims) do
            if c.channel=="loan" and c.target==e and c.item==id then loaned=loaned+c.left end
        end
        return {item=id,category=id=="sim.snack" and "consumable" or "tool",count=count+loaned,loaned=loaned,equipped=e.item==id}
    end
    local function endEquip(e,id)
        if e.item==id and itemInfo(e,id).count==0 then
            releaseWhere(function(c) return c.target==e and c.channel=="item" end)
        end
    end
    inspect("Inventory.items",function(e,category)
        if not checkItem(e) then return foreign() end
        local items={}
        for _,id in ipairs({"sim.snack","sim.tool"}) do
            local item=itemInfo(e,id)
            if item.count>0 and (not category or item.category==category) then items[#items+1]=item end
        end
        return items
    end)
    inspect("Inventory.count",function(e,id)
        if not checkItem(e) then return foreign() end
        if not nameValid(id) then return invalid() end
        if assets[id]~="item" then return missing() end
        return itemInfo(e,id).count
    end)
    inspect("Inventory.equipped",function(e)
        if not checkItem(e) then return foreign() end
        return e.item and itemInfo(e,e.item)
    end)
    work("Inventory.lend",function(j,a)
        local id,n=a[2],a[3] or 1
        if not nameValid(id) or not near(n,1,99) then return invalid() end
        if assets[id]~="item" then return missing() end
        return claim("loan",nil,j.e,function(c)
            c.item,c.left=id,n
            return function()
                c.left=0
                endEquip(j.e,id)
            end
        end)
    end,{target="inventory"})
    work("Inventory.consume",function(j,a)
        local c,n=j.claim,a[2] or 1
        if c.item~="sim.snack" then return unsupported() end
        if not near(n,1,99) then return invalid() end
        if c.left<n then return unavailable() end
        c.left=c.left-n
        if c.left==0 then R.release(c.lease) end
        return true
    end,{lease="loan"})
    work("Inventory.equip",function(j,a)
        if not nameValid(a[2]) then return invalid() end
        if assets[a[2]]~="item" or itemInfo(j.e,a[2]).count==0 then return missing() end
        if a[2]~="sim.tool" then return denied() end
        return property(j.e,"item",a[2])
    end,{target="inventory"})

    -- AI and routes use straight-line travel on the same flat map. The blocked flag closes it.
    inspect("AI.state",function(e)
        if e.owner~=owner then return foreign() end
        local d=e.directive
        if d then return {action=d.action,destination=d.goal,blocked=w.blocked or not w.loaded} end
        return nil
    end)
    local function directive(e,info,ttl)
        if e.directive or e.vehicle or e.clips.fullBody then return conflict() end
        return claim("intent","entity."..e.id..".intent",e,function(c)
            e.directive=info
            c.other=info.target
            return function() e.directive=nil end
        end,ttl)
    end
    work("AI.waitAt",function(j,a)
        if not near(a[2],100,60000) then return invalid() end
        return directive(j.e,{action="wait"},a[2])
    end,owned)
    work("AI.follow",function(j,a)
        local target=resolve(a[2])
        if not target or not target.live then return stale() end
        if target~=w.player and target.owner~=owner then return foreign() end
        if not near(a[3] or 3,1,15) then return invalid() end
        local other=target
        while other do
            if other==j.e then return conflict() end
            other=other.directive and other.directive.target
        end
        return directive(j.e,{action="follow",target=target,radius=a[3] or 3,speed=2})
    end,owned)
    work("AI.patrol",function(j,a)
        if not near(#a[2],2,16) or not near(a[3] or 1.5,0.5,6) then return invalid() end
        for _,p in ipairs(a[2]) do if distance(p,position(j.p))>150 then return invalid() end end
        if w.blocked or w.water then return missing() end
        return directive(j.e,{action="patrol",points=a[2],index=1,goal=a[2][1],speed=a[3] or 1.5})
    end,{player=true,target="owned"})
    work("AI.enter",function(j,a)
        if j.e.directive then return busy() end
        return enter(j.e,resolve(a[2]),a[3])
    end,owned)
    work("AI.leave",function(j)
        if j.e.directive or not j.e.vehicle or j.e.vehicle.owner~=owner then return busy() end
        return leave(j.e)
    end,owned)
    local function planTrip(j,a)
        local opt=a[3] or {}
        local drive=j.op=="AI.driveTo"
        j.timeoutMs=opt.timeoutMs or 20000
        j.speed=opt.speed or (drive and 12 or 1.5)
        j.radius=opt.radius or 2
        if not near(j.timeoutMs,1000,60000) or not near(j.speed,drive and 1 or 0.5,drive and 30 or 6)
            or not near(j.radius,0.5,10) or distance(a[2],position(j.p))>150 then return invalid() end
        j.car=j.e.vehicle
        j.intent={action=drive and "drive" or "walk",goal=a[2]}
        j.cleanup=function()
            if j.e.directive==j.intent then j.e.directive=nil end
        end
        return true
    end
    local function travel(j,a)
        local e=j.e
        if e.vehicle~=j.car then return stale() end
        if e.clips.fullBody or (e.directive and e.directive~=j.intent) then return busy() end
        if j.intent.action=="drive" then
            if not j.car or j.car.owner~=owner then return foreign() end
            if j.car.seats[0]~=e or j.p.vehicle==j.car then return busy() end
        elseif j.car then return busy() end
        if w.water or w.blocked then return missing() end
        local mover=j.car or e
        e.directive=j.intent
        if not w.loaded then return nil end
        mover.pose.position=approach(position(mover),a[2],j.speed*w.step)
        if distance(position(mover),a[2])<=j.radius then return true end
        return nil
    end
    work("AI.walkTo",travel,{player=true,target="owned",prepare=planTrip})
    work("AI.driveTo",travel,{player=true,target="owned",prepare=planTrip})

    local function route(points,mode)
        if not near(#points,2,256) then return invalid() end
        local n=0
        for i,p in ipairs(points) do
            if not publicPoint(p) then return invalid() end
            if i>1 then n=n+distance(points[i-1],p) end
        end
        if n>20000 or n<=0 then return invalid() end
        if w.water or w.blocked then return missing() end
        return {points=points,mode=mode,distance=n,durationMs=math.ceil(n*1000/(mode=="walking" and 1.5 or 12))}
    end
    local function progress(c)
        local plan=c.plan
        local p=position(w.player)
        local points=plan.points
        local k=c.nextIndex
        while k<#points and distance(p,points[k])<=5 do k=k+1 end
        c.nextIndex=k
        local a,b=points[k-1],points[k]
        local d=minus(b,a)
        local ratio=math.max(0,math.min(1,dot(minus(p,a),d)/math.max(1e-8,dot(d,d))))
        local projected=plus(a,scale(d,ratio))
        local remaining=distance(projected,b)
        for i=k+1,#points do remaining=remaining+distance(points[i-1],points[i]) end
        if k==#points and distance(p,b)<=5 then c.arrived=true end
        return {nextIndex=k,remaining=c.arrived and 0 or remaining,arrived=c.arrived or false,offRoute=not c.arrived and distance(p,projected)>25}
    end
    work("Route.plan",function(_,a)
        if not w.loaded then return nil end
        local points={a[1]}
        if #(a[4] or {})>8 then return invalid() end
        for _,p in ipairs(a[4] or {}) do points[#points+1]=p end
        points[#points+1]=a[2]
        return route(points,a[3] or "driving")
    end)
    work("Route.show",function(j,a)
        if not w.loaded then return unavailable() end
        local plan=route(a[1].points,a[1].mode)
        if not plan or math.abs(plan.distance-a[1].distance)>0.01 or plan.durationMs~=a[1].durationMs then return invalid() end
        return claim("route","route",j.p,function(c)
            c.plan,c.color,c.nextIndex=plan,a[2],2
            c.state=progress(c)
            j.effect={route=plan,color=a[2]}
        end)
    end,player)
    read("Route.progress",function(lease)
        local c=claims[lease]
        if not c or not R.active(lease) then return stale() end
        if c.channel~="route" then return invalid() end
        return c.state
    end)
    work("Route.reroute",function(j)
        if not w.loaded then return nil end
        local c=j.claim
        local path={position(j.p)}
        for i=c.nextIndex,#c.plan.points do path[#path+1]=c.plan.points[i] end
        local nextPlan,err=route(path,c.plan.mode)
        if not nextPlan then return nil,err end
        c.plan,c.nextIndex,c.arrived=nextPlan,2,false
        c.state=progress(c)
        j.effect={route=nextPlan,color=c.color}
        return true
    end,{player=true,lease="route"})

    local function advanceWorld(dt)
        local ids={}
        for id in pairs(w.entities) do ids[#ids+1]=id end
        table.sort(ids)
        for _,id in ipairs(ids) do
            local e=w.entities[id]
            if e.owner==owner and not e.parent and not e.frozen and e.mass and e.kind~="ped" and not (e.seats and occupied(e)) then
                if e.force then
                    local t=math.max(0,math.min(dt,(e.force.ends-R.time)/1000+dt))
                    e.velocity=plus(e.velocity,scale(e.force.acceleration,t*w.scale))
                end
                local v=e.velocity
                v.z=v.z-9.81*e.gravity*w.step
                if length(v)>60 then v=scale(v,60/length(v)) end
                local p=plus(position(e),scale(v,w.step))
                if p.z<w.groundZ+1 then p.z,v.z=w.groundZ+1,math.max(0,v.z) end
                e.pose.position,e.velocity=p,v
            end
            local d=e.directive
            if d and d.speed and not w.blocked and w.loaded then
                local aim=d.target and position(d.target) or d.goal
                local gap=distance(position(e),aim)-(d.radius or 0)
                if gap>0 then e.pose.position=approach(position(e),aim,math.min(gap,d.speed*w.step)) end
                if d.points and distance(position(e),aim)<0.1 then
                    d.index=d.index%#d.points+1
                    d.goal=d.points[d.index]
                end
            end
        end
        for _,e in pairs(w.entities) do if e.parent then followParent(e) end end
        releaseWhere(function(c)
            local target=c.target
            if c.channel=="clip" then
                local x=(R.time-c.start)*c.info.rate/1000
                c.info.progress=x%1
                if (not c.info.looping and x>=1) or target.vehicle or (target==w.player and length(motion(target))>0) then return true end
            elseif c.channel=="route" then c.state=progress(c)
            elseif c.payload and c.payload.position then
                if target~=w then
                    local off=c.payload.attachment and c.payload.attachment.offset
                    c.payload.position=off and plus(position(target),rotate(off,target.pose.rotation)) or position(target)
                end
                if c.channel~="blip" and (not w.player or distance(c.payload.position,position(w.player))>100) then return true end
            end
            return (c.expires and R.time>=c.expires) or (target and target~=w and not target.live)
        end)
        cameras()
    end

    local last
    R.hook("beforeTick",function()
        publishing=false
        flushUndo()
        w.now=R.time
        local deltaMs=last and R.time-last or 0
        local dt=deltaMs/1000
        last=R.time
        w.step=dt*w.scale
        local scaledMs=deltaMs*w.scale
        w.elapsedMs=w.elapsedMs+scaledMs
        if not w.frozen and not w.clockOverride then w.clockMs=(w.clockMs+scaledMs)%dayMs end
        if w.blend and R.time>=w.blend.start+w.blend.ms then
            w.weather,w.blend=w.blend.dest,nil
        end
        local old,car=w.player,w.player and w.player.vehicle
        patch(R.snapshot or {})
        if mapProfile and (old~=w.player or not ready()) then
            releaseWhere(function(c) return c.channel=="blip" end)
        end
        if mapProfile and car and (old~=w.player or car~=w.player.vehicle or not ready()) then
            for _,kind in ipairs({"EntityRef","VehicleRef"}) do
                if car[kind] then R.invalidate(car[kind]) car[kind]=nil end
            end
        end
        advanceWorld(dt)
    end)
    R.hook("tick",function()
        for _,e in pairs(w.entities) do if e.parent then followParent(e) end end
        cameras()
        publishing=true
    end)
    R.hook("suspend",function()
        last=nil publishing=false flushUndo()
        if R.config.installStatus and w.player then
            local function expire(e)
                if not e then return end
                for _,key in ipairs({types[e.kind],"EntityRef"}) do
                    if e[key] then R.invalidate(e[key]) e[key]=nil end
                end
            end
            expire(w.player.vehicle)
            expire(w.player)
        end
    end)
    R.hook("grants",function()
        publishing=false
        flushUndo()
        local lost={}
        for _,e in pairs(w.entities) do
            if e.owner==owner and not R.grants[e.kind..".spawn"] then lost[#lost+1]=e end
        end
        for _,e in ipairs(lost) do
            if e.seats and occupied(e) then
                releaseWhere(function(c) return c.target==e or c.other==e end)
                e.owner=nil
            else
                vacate(e)
            end
        end
    end)
    R.hook("stop",function()
        publishing=false
        flushUndo()
        local all={}
        for _,e in pairs(w.entities) do if e.owner==owner then all[#all+1]=e end end
        for _,e in ipairs(all) do
            if e.seats and occupied(e) then e.owner=nil else vacate(e) end
        end
    end)
    R.hook("evict",function(h)
        if claims[h] then R.release(h) end
        local e=resolve(h)
        if e and e.owner==owner and not (e.seats and occupied(e)) then vacate(e) end
    end)
end

