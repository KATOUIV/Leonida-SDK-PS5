-- Trusted simulator tests run by tools/runtime_tests.py, shared by Lua and Luau.
return function(new)
    local function expect(r,ok,err)
        if not ok then
            local event=r.events[#r.events]
            local message=type(err)=="table" and err.message or err
            error(tostring(message or (event and event.data.message) or r.state))
        end
        assert(r.state=="running")
    end
    local function start(grants,body,overrides)
        local r=new(grants,overrides)
        expect(r,r.start(function(L) body(L) end))
        return r
    end
    local function step(r,time,patch) expect(r,r.tick(time,patch or {})) end
    local function stop(r)
        assert(r.stop("stopped") and r.state=="stopped")
        for _,event in ipairs(r.events) do assert(event.kind~="cleanupError") end
    end
    local function expectError(code,value,err)
        assert(value==nil and err and err.code==code,"Expected "..code..", got "..tostring(err and err.code))
    end
    local function pos(x,y,z) return {x=x,y=y,z=z} end
    local driver={player={id="p1",vehicle="v1",seat=0,position=pos(0,0,2)},vehicles={v1={speed=10,body=0.25,engine=0.3}},
        world={waypoint=pos(50,20,7),groundZ=2}}
    do
        local trip,car,repair,readSpeed
        local r=start({"vehicle.read","vehicle.repair","player.read","player.teleport","world.read"},function(L)
            L.Events.onDraw(function()
                local seated=L.Player.vehicle()
                readSpeed=L.Vehicle.speed(seated)
                expectError("WRONG_PHASE",L.Player.teleportToWaypoint())
            end)
            L.Events.onTick(function(t)
                if t.sequence==1 then
                    car=assert(L.Player.vehicle())
                    assert(L.Vehicle.speed(car)==10 and L.Player.seat()==0)
                    assert(L.World.waypoint().z==7)
                    local state=L.Vehicle.condition(car)
                    state.body=0
                    assert(L.Vehicle.condition(car).body==0.25)
                    trip=assert(L.Player.teleportToWaypoint())
                    repair=assert(L.Vehicle.repair(car))
                    assert(L.Task.status(trip)=="pending")
                    expectError("BUSY",L.Player.teleportToWaypoint())
                elseif t.sequence==2 then
                    assert(L.Task.result(trip))
                    expectError("STALE_HANDLE",L.Task.result(trip))
                    assert(L.Task.result(repair) and L.Vehicle.condition(car).body==1)
                    assert(L.Player.position().x==50 and L.Player.position().z==3 and L.Vehicle.speed(car)==0)
                elseif t.sequence==3 then
                    assert(L.Player.vehicle()==nil)
                    expectError("STALE_HANDLE",L.Vehicle.speed(car))
                    expectError("NOT_FOUND",L.Player.teleportToWaypoint())
                else
                    assert(L.Player.position()==nil)
                    expectError("NOT_READY",L.Player.teleportToWaypoint())
                end
            end)
        end)
        step(r,0,driver)
        r.draw(1,1920,1080)
        assert(readSpeed==10)
        step(r,20)
        step(r,40,{vehicles={v1=false},world={waypoint=false}})
        step(r,60,{player=false})
        stop(r)
    end
    do
        local pending
        local r=start({"player.read","player.teleport"},function(L)
            L.Events.onTick(function(t)
                if t.sequence==1 then pending=assert(L.Player.teleportToWaypoint())
                elseif t.sequence==2 then
                    expectError("CONFLICT",L.Task.result(pending))
                    pending=assert(L.Player.teleportToWaypoint())
                elseif t.sequence==3 then
                    assert(L.Task.status(pending)=="pending")
                elseif t.sequence==4 then
                    expectError("TIMEOUT",L.Task.result(pending))
                    pending=assert(L.Player.teleportToWaypoint())
                    assert(L.Task.cancel(pending))
                else
                    expectError("CANCELLED",L.Task.result(pending))
                end
                assert(L.Player.position().x==0)
            end)
        end)
        step(r,0,driver)
        step(r,10,{world={waypoint=pos(12,13,0)}})
        step(r,30,{world={loaded=false}})
        step(r,2800)
        step(r,3100,{world={loaded=true}})
        stop(r)
    end
    do
        local weather,other,clock,slow,lease,timeScale
        local r=start({"world.read","world.weather","world.time"},function(L)
            L.Events.onTick(function(t)
                if t.sequence==1 then
                    weather=assert(L.World.setWeather("rain",100))
                    other=assert(L.World.setWeather("fog",0))
                    clock=assert(L.World.clockAt({hour=17,minute=15,second=11},true))
                    slow=assert(L.World.slowMotion(0.5))
                elseif t.sequence==2 then
                    lease=assert(L.Task.result(weather))
                    expectError("CONFLICT",L.Task.result(other))
                    assert(L.Task.result(clock))
                    timeScale=assert(L.Task.result(slow))
                    assert(L.World.timeScale()==0.5 and L.World.clock().hour==17)
                elseif t.sequence==3 then
                    assert(L.World.weather().blend==0.5)
                elseif t.sequence==4 then
                    assert(L.World.weather().current=="rain")
                    assert(L.Lease.release(lease) and not L.Lease.release(lease))
                else
                    assert(L.World.weather().current=="clear")
                    assert(not L.Lease.active(timeScale) and L.World.timeScale()==1 and L.World.clock().hour==12)
                    expectError("DENIED",L.World.slowMotion(0.5))
                end
            end)
        end)
        step(r,0)
        step(r,10)
        step(r,60)
        step(r,110)
        r.setGrants({"world.read"})
        step(r,120)
        stop(r)
    end
    do
        local task,vehicle,enter,removed,entity
        local r=start({"player.read","player.seat","vehicle.spawn","vehicle.read","entity.read","entity.delete"},function(L)
            L.Events.onTick(function(t)
                if t.sequence==1 then
                    local spec={model="sim.bike",position=pos(1,5,0)}
                    task=assert(L.Vehicle.spawn(spec))
                    spec.position.x=100
                    assert(L.Catalog.find("vehicle","sim.bike"))
                elseif t.sequence==2 then
                    vehicle=assert(L.Task.result(task))
                    entity=assert(L.Vehicle.entity(vehicle))
                    assert(L.Entity.owned(entity) and L.Entity.pose(entity).position.x==1)
                    enter=assert(L.Player.enter(vehicle))
                elseif t.sequence==3 then
                    assert(L.Task.result(enter) and L.Player.vehicle()==vehicle)
                    removed=assert(L.Entity.remove(entity))
                    enter=assert(L.Player.leaveVehicle())
                elseif t.sequence==4 then
                    expectError("BUSY",L.Task.result(removed))
                    assert(L.Task.result(enter) and not L.Player.vehicle())
                    removed=assert(L.Entity.remove(entity))
                else
                    assert(L.Task.result(removed))
                    assert(L.Entity.exists(entity)==false)
                    expectError("STALE_HANDLE",L.Vehicle.speed(vehicle))
                end
            end)
        end)
        step(r,0,{player={id="one"}})
        for t=10,40,10 do step(r,t) end
        stop(r)
    end

    -- Model probes with explicit commands and results. The test owns a single fresh simulator.
    local all={
        "player.read",
        "player.protect",
        "player.health",
        "player.teleport",
        "player.wanted",
        "player.control",
        "player.seat",
        "entity.read",
        "entity.move",
        "entity.appearance",
        "entity.delete",
        "ped.read",
        "ped.spawn",
        "ped.write",
        "vehicle.read",
        "vehicle.spawn",
        "vehicle.repair",
        "vehicle.write",
        "vehicle.appearance",
        "object.read",
        "object.spawn",
        "object.write",
        "world.read",
        "world.query",
        "world.time",
        "world.weather",
        "animation.read",
        "animation.play",
        "animation.player",
        "physics.read",
        "physics.write",
        "camera.read",
        "camera.control",
        "audio.play",
        "blip.write",
        "hud.notify",
        "hud.visibility",
        "particle.play",
        "ai.command",
        "ai.read",
        "inventory.read",
        "inventory.grant",
        "inventory.equip",
        "route.plan",
        "route.display",
    }
    do
        local r=start(all,function(L)
            assert(not L.SDK.supports("Player.vehicle") and not L.SDK.supports("World.advance"))
        end,{simulated=false})
        stop(r)
    end
    local function scenario(run)
        local tick
        local r=start(all,function(L)
            L.Events.onTick(function() tick(L) end)
        end)
        local now=0
        local function nextStep(ms,patch,fn)
            tick=fn
            now=now+ms
            step(r,now,patch)
        end
        run(nextStep)
        stop(r)
    end
    local function pose(x,y,z) return {position=pos(x,y,z),rotation=pos(0,0,0)} end
    local function result(L,t) local v,err=L.Task.result(t) assert(not err,err and err.code) return v end
    local function rejected(L,code,t) expectError(code,L.Task.result(t)) end
    scenario(function(nextStep)
        local p,h,t,anim,loan,equip,loan2,food,marker,note,route,routeLease
        local style={icon="flag",label="Lap",color={r=230,g=200,b=180,a=255}}
        nextStep(0,{player={id="a",health=35,wanted=4,inventory={["sim.snack"]=3}}},function(L)
            p=assert(L.Player.ped())
            h=assert(L.Ped.entity(p))
            assert(L.Player.vitals().health==35 and L.Player.pursuit().level==4)
            assert(L.Entity.exists(h) and not L.Entity.owned(h) and L.Entity.asPed(h)==p)
            assert(L.Entity.kind(h)=="ped" and L.Entity.model(h)=="sim.ped")
            assert(L.Entity.forward(h).y==1 and L.Entity.offset(h,pos(0,5,0)).y==5)
            assert(not L.Entity.asObject(h) and L.Entity.visible(h) and L.Entity.bounds(h).minimum.x<0)
            expectError("NOT_OWNED",L.Entity.remove(h))
            expectError("STALE_HANDLE",L.Vehicle.speed({}))
            t={
                L.Player.heal(5),L.Player.restoreArmour(15),L.Player.invincible(),L.Player.suppressRagdoll(),
                L.Player.limitWanted(1),L.Player.clearPursuit(),L.Player.restrict({"jump"},500),
                L.Animation.playLocal({clip="sim.wave",loop=true}),L.Inventory.lend(p,"sim.snack",4),
                L.Inventory.lend(p,"sim.tool"),L.Blip.place(pos(10,0,1),style),L.HUD.prompt("First lap"),
                L.Route.plan(pos(0,0,1),pos(20,0,1),"walking",{pos(10,0,1)}),
                L.Blip.track(h,style),L.HUD.hide({"radar"}),L.HUD.notify("Ready"),
                L.Player.heal(0),L.HUD.notify(""),L.World.advance(3600),L.World.ground(pos(2,3,7)),
                L.World.raycast({origin=pos(20,0,10),target=pos(20,0,-10)})
            }
            assert(L.Player.vitals().health==35 and L.Inventory.count(p,"sim.snack")==3)
        end)
        nextStep(20,nil,function(L)
            assert(L.Player.vitals().health==40 and L.Player.vitals().armour==15)
            assert(L.Player.pursuit().level==0 and L.Player.pursuit().maximum==1)
            for i=1,7 do assert(result(L,t[i])) end
            anim,food,loan=result(L,t[8]),result(L,t[9]),result(L,t[10])
            marker,note,route=result(L,t[11]),result(L,t[12]),result(L,t[13])
            assert(route.distance==20 and #route.points==3)
            for i=14,16 do assert(result(L,t[i])) end
            rejected(L,"INVALID_ARGUMENT",t[17])
            rejected(L,"INVALID_ARGUMENT",t[18])
            assert(result(L,t[19]) and L.World.clock().hour==13)
            assert(result(L,t[20]).hit.point.z==0 and result(L,t[21]).hit.normal.z==1)
            assert(L.Inventory.count(p,"sim.snack")==7 and #L.Inventory.items(p)==2)
            assert(L.Animation.current(p,"fullBody").clip=="sim.wave")
            t={L.Inventory.equip(p,"sim.tool"),L.Inventory.consume(food),L.HUD.updatePrompt(note,"Lap 2"),
                L.Blip.move(marker,pos(20,0,1)),L.Blip.restyle(marker,style),L.Route.show(route),
                L.Animation.seek(anim,0.5),L.Inventory.consume(loan)}
        end)
        nextStep(20,nil,function(L)
            equip=result(L,t[1])
            for i=2,5 do assert(result(L,t[i])) end
            routeLease=result(L,t[6])
            rejected(L,"NOT_OWNED",t[7])
            rejected(L,"UNSUPPORTED",t[8])
            assert(L.Inventory.count(p,"sim.snack")==6 and L.Inventory.equipped(p).item=="sim.tool")
            assert(L.Route.progress(routeLease).remaining==20)
            assert(L.Lease.release(food))
            loan2=L.Route.reroute(routeLease)
            assert(L.Lease.release(loan))
        end)
        nextStep(20,{player={position=pos(10,0,1)}},function(L)
            assert(result(L,loan2) and L.Route.progress(routeLease).remaining==10)
            assert(L.Inventory.count(p,"sim.snack")==3 and not L.Inventory.equipped(p))
            assert(not L.Lease.active(equip))
        end)
        nextStep(20,{player={id="b"}},function(L)
            assert(not L.Entity.exists(h) and not L.Lease.active(routeLease) and not L.Lease.active(anim))
            expectError("STALE_HANDLE",L.Ped.vitals(p))
        end)
    end)
    scenario(function(nextStep)
        local t,object,actor,h,p,clip,freeze,attached,car
        nextStep(0,{player={id="p"}},function(L)
            t={L.Object.spawn({model="sim.box",pose=pose(4,0,1),dynamic=true}),
                L.Ped.spawn({model="sim.ped",position=pos(0,5,0)})}
            expectError("LIMIT",L.Vehicle.spawn({model="sim.car",position=pos(0,12,1)}))
        end)
        nextStep(10,nil,function(L)
            object,actor=result(L,t[1]),result(L,t[2])
            h,p=L.Object.entity(object),L.Ped.entity(actor)
            assert(L.Object.dynamic(object) and L.Physics.mass(h)==10)
            assert(L.Ped.vitals(actor).alive and not L.Ped.vehicle(actor) and L.Ped.seat(actor)==nil)
            assert(L.Entity.same(h,h) and L.Entity.asObject(h)==object and L.Entity.asPed(p)==actor)
            assert(#L.World.nearby({origin=pos(0,0,1),radius=10,ownedOnly=true})==2)
            t={L.Physics.setVelocity(h,pos(2,0,0)),L.Physics.impulse(h,pos(10,0,0)),
                L.Physics.force(h,pos(10,0,0),100),L.Physics.gravity(h,0),
                L.Animation.play(actor,{clip="sim.wave",layer="upperBody",loop=true}),
                L.Ped.dress(actor,{{slot="torso",item="sim.jacket"}}),
                L.Ped.heal(actor),L.Ped.protect(actor),L.Ped.ragdoll(actor,150),
                L.Vehicle.spawn({model="sim.car",position=pos(0,12,1)})}
        end)
        nextStep(20,nil,function(L)
            for i=1,4 do assert(result(L,t[i])) end
            clip=result(L,t[5])
            for i=6,9 do assert(result(L,t[i])) end
            assert(L.Ped.outfit(actor)[1].item=="sim.jacket" and L.Ped.isRagdoll(actor))
            car=result(L,t[10])
            assert(L.Physics.motion(h).velocity.x==3)
            assert(L.Vehicle.class(car)=="car" and L.Vehicle.gear(car)==0 and #L.Vehicle.seats(car)==4)
            t={L.Animation.seek(clip,0.4),L.Physics.freeze(h),L.Entity.opacity(p,30),
                L.Vehicle.refuel(car),L.Vehicle.upright(car),L.Vehicle.engine(car,true),
                L.Vehicle.lights(car,"high"),L.Vehicle.door(car,1,true),
                L.Vehicle.customize(car,{{slot="wheels",variant="sim.sport"}}),
                L.Vehicle.paintBody(car,{primary={r=30,g=20,b=10,a=255}})}
        end)
        nextStep(200,nil,function(L)
            assert(result(L,t[1]) and L.Animation.current(actor,"upperBody").progress==0.4)
            freeze=result(L,t[2])
            assert(L.Physics.motion(h).velocity.x==0 and L.Entity.pose(h).position.x>4)
            for i=3,10 do assert(result(L,t[i])) end
            assert(L.Vehicle.engineRunning(car) and L.Vehicle.paint(car).primary.r==30 and #L.Vehicle.styles(car,"wheels")==2)
            assert(L.Lease.release(freeze))
            t={L.Entity.attach(object,p,{offset=pos(0,0,2),rotation=pos(0,0,0)}),
                L.AI.walkTo(actor,pos(0,7,1),{speed=4,radius=0.5})}
        end)
        nextStep(100,nil,function(L)
            attached=result(L,t[1])
            assert(L.Object.parent(object)==p and L.Task.status(t[2])=="pending")
            assert(L.AI.state(actor).action=="walk")
        end)
        nextStep(500,nil,function(L)
            assert(result(L,t[2]) and L.AI.state(actor)==nil)
            assert(L.Lease.release(attached))
            t={L.AI.enter(actor,car,0),L.Entity.move(h,pose(10,0,1))}
        end)
        nextStep(20,nil,function(L)
            assert(result(L,t[1]) and result(L,t[2]) and L.Vehicle.driver(car)==actor)
            local c=L.Vehicle.entity(car)
            assert(L.Entity.asVehicle(c)==car)
            t=L.AI.driveTo(actor,pos(0,14,1))
        end)
        nextStep(200,nil,function(L)
            assert(result(L,t))
            t=L.AI.leave(actor)
        end)
        nextStep(10,nil,function(L)
            assert(result(L,t) and not L.Vehicle.driver(car))
            local player=L.Player.ped()
            t={L.AI.follow(actor,player),L.AI.patrol(actor,{pos(2,2,1),pos(5,5,1)}),L.AI.waitAt(actor,500)}
        end)
        nextStep(10,nil,function(L)
            assert(result(L,t[1]))
            rejected(L,"CONFLICT",t[2])
            rejected(L,"CONFLICT",t[3])
        end)
    end)

    scenario(function(nextStep)
        local tasks,cam,loop,fx,box,actor
        local shot={pose=pose(0,-5,2),fov=75}
        local view={pose=pose(0,-8,2),fov=60}
        nextStep(0,{player={id="p"}},function(L)
            assert(L.Player.hasControl() and L.Camera.view().fov==60)
            local p=L.Camera.project(pos(0,0,2))
            assert(p.inside and p.point.x==0.5 and p.point.y==0.5)
            assert(L.Camera.ray(p.point).direction.y==1)
            assert(not L.Camera.project(pos(0,-10,2)))
            actor=L.Player.ped()
            local h=L.Ped.entity(actor)
            tasks={
                L.Camera.activate(shot,0),L.Camera.follow(h,pos(0,-3,1)),
                L.Audio.play("sim.chime"),L.Audio.playAt("sim.chime",pos(1,0,1)),
                L.Audio.loopAt("sim.chime",pos(0,2,1)),L.Audio.follow("sim.chime",h),
                L.Particle.burst("sim.spark",pose(0,5,1)),L.Particle.loop("sim.spark",pose(3,5,1)),
                L.Particle.attach("sim.spark",h,{offset=pos(0,0,2),rotation=pos(0,0,0)}),
                L.Object.spawn({model="sim.box",pose=pose(4,4,1)}),
                L.Audio.play("unknown"),L.Player.teleport(pos(3,0,1),{heading=90})}
        end)
        nextStep(10,nil,function(L)
            cam=result(L,tasks[1])
            assert(L.Camera.view().fov==75)
            rejected(L,"CONFLICT",tasks[2])
            for i=3,9 do
                local value=result(L,tasks[i])
                assert(value)
                if i==5 then loop=value elseif i==8 then fx=value end
            end
            box=result(L,tasks[10])
            rejected(L,"NOT_FOUND",tasks[11])
            assert(result(L,tasks[12]) and L.Player.position().x==3)
            tasks={L.Camera.update(cam,view,50),L.Audio.fade(loop,0,100),L.Particle.update(fx,{scale=1.5}),
                L.Object.collision(box,false),L.Object.scale(box,2),L.Audio.fade(fx,0.5,50)}
        end)
        nextStep(20,nil,function(L)
            assert(result(L,tasks[1]) and L.Task.status(tasks[2])=="pending")
            for i=3,5 do assert(result(L,tasks[i])) end
            rejected(L,"INVALID_ARGUMENT",tasks[6])
        end)
        nextStep(100,nil,function(L)
            assert(L.Camera.view().fov==60 and result(L,tasks[2]))
            assert(L.Lease.release(cam))
            tasks=L.Camera.path({{view=shot,timeMs=0},{view=view,timeMs=200}})
        end)
        nextStep(10,nil,function(L)
            cam=result(L,tasks)
            assert(L.Lease.active(cam))
        end)
        nextStep(100,nil,function(L)
            assert(L.Camera.view().fov==67.5)
        end)
        nextStep(100,nil,function(L)
            assert(not L.Lease.active(cam))
            local h=L.Ped.entity(actor)
            tasks=L.Camera.follow(h,pos(0,-3,1))
        end)
        nextStep(10,nil,function(L)
            assert(result(L,tasks))
            assert(math.abs(L.Camera.view().pose.position.x-6)<0.001)
        end)
    end)
    do
        local tr,weather,first,second
        local r=start(all,function(L)
            L.Events.onTick(function(t)
                if t.sequence==1 then
                    tr=L.Player.teleportToWaypoint()
                    weather=L.World.setWeather("rain",0)
                    first=L.Ped.spawn({model="sim.ped",position=pos(1,2,0)})
                    second=L.Ped.spawn({model="sim.ped",position=pos(5,2,0)})
                    expectError("LIMIT",L.Object.spawn({model="sim.box",pose=pose(8,3,1)}))
                else
                    rejected(L,"CANCELLED",tr)
                    rejected(L,"CANCELLED",weather)
                    rejected(L,"CANCELLED",first)
                    rejected(L,"CANCELLED",second)
                    assert(L.World.weather().current=="clear")
                    assert(L.Ped.spawn({model="sim.ped",position=pos(4,4,0)}))
                end
            end)
        end)
        step(r,0,driver)
        r.suspend()
        r.resume()
        step(r,100)
        stop(r)
    end

    scenario(function(nextStep)
        local protection,fall,loan,entity
        nextStep(0,{player={health=80}},function(L)
            protection=L.Player.invincible()
            fall=L.Player.suppressRagdoll()
            loan=L.Object.spawn({model="sim.box",pose=pose(8,8,1)})
        end)
        nextStep(20,nil,function(L)
            protection=result(L,protection)
            fall=result(L,fall)
            local object=result(L,loan)
            entity=L.Object.entity(object)
            loan=L.Entity.opacity(entity,0)
        end)
        nextStep(20,{player={damage=8,ragdollMs=100}},function(L)
            local p=L.Player.ped()
            assert(L.Player.vitals().health==80 and not L.Ped.isRagdoll(p))
            assert(L.Lease.release(protection) and L.Lease.release(fall))
            local invisible=result(L,loan)
            assert(not L.Entity.visible(entity))
            assert(L.Lease.release(invisible))
            assert(not L.Entity.visible(entity)) -- still the same snapshot
        end)
        nextStep(20,{player={damage=8,ragdollMs=100}},function(L)
            local p=L.Player.ped()
            assert(L.Player.vitals().health==72 and L.Ped.isRagdoll(p))
            assert(L.Entity.visible(entity))
        end)
    end)
    do
        local pending,entity
        local r=start(all,function(L)
            L.Events.onTick(function(t)
                if t.sequence==1 then pending=L.Object.spawn({model="sim.box",pose=pose(8,8,1)})
                elseif t.sequence==2 then
                    local box=result(L,pending)
                    entity=L.Object.entity(box)
                    assert(L.Entity.exists(entity))
                else
                    assert(not L.Entity.exists(entity))
                end
            end)
        end)
        step(r,0,driver)
        step(r,10)
        r.setGrants({"entity.read"})
        step(r,20)
        stop(r)
    end

end

