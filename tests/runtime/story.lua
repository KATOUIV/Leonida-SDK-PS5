-- Trusted external-host test double. No game, I/O or adapter dependencies.
return function(new)
    local permissions={"player.read","vehicle.read","world.read","player.health","player.protect","world.time","player.teleport","vehicle.repair"}
    local function expect(code,value,err)
        assert(value==nil and err and err.code==code,"Expected "..code.." got "..tostring(err and err.code))
    end
    local function checked(ok,err)
        if not ok then error(tostring(err)) end
    end
    local function snapshot(overrides)
        local s={ped=7,vehicle=12,speed=10,x=1,y=4,z=3,health=90,maxHealth=100,
                 hour=10,minute=35,second=50,waypointX=0,waypointY=25,driver=true}
        for k,v in pairs(overrides or {}) do s[k]=v end
        return s
    end
    local function fake()
        local h={sent={},replies={},polls={},cancelled={},released={}}
        function h.submit(name,value)
            if h.reject then return nil,h.reject end
            local id=#h.sent+1
            h.sent[id]={operation=name,number=value}
            return id
        end
        function h.poll(id)
            assert(h.sent[id] and not h.cancelled[id] and not h.released[id])
            h.polls[id]=(h.polls[id] or 0)+1
            local value=h.replies[id]
            if type(value)=="string" then return nil,value end
            return value
        end
        function h.cancel(id)
            assert(h.sent[id] and not h.cancelled[id] and not h.released[id])
            h.cancelled[id]=true
        end
        function h.release(id)
            assert(h.sent[id] and not h.cancelled[id] and not h.released[id])
            h.released[id]=true
        end
        return h
    end
    local function run(test,host,options)
        host=host or fake()
        local config=options or {}
        config.simulated,config.story=false,host
        local r=new(permissions,config)
        local onTick,onDraw
        checked(r.start(function(L)
            L.Events.onTick(function() if onTick then onTick(L) end end)
            L.Events.onDraw(function() if onDraw then onDraw(L) end end)
        end))
        local function tick(time,s,fn)
            onTick=fn
            checked(r.tick(time,s))
            assert(r.state=="running")
        end
        local function draw(time,fn)
            onDraw=fn
            r.draw(time,1920,1080)
            assert(r.state=="running")
        end
        test(r,host,tick,draw)
        if r.state=="running" then assert(r.stop("stopped")) end
        assert(r.state=="stopped")
        for _,e in ipairs(r.events) do assert(e.kind~="cleanupError") end
        return host
    end

    -- Restricted hosts can omit an entire namespace or a single operation.
    local all=new({}).config.registry
    local small={}
    for _,name in ipairs({"SDK.supports","Events.onTick","Events.onDraw","Player.position","Player.heal"}) do
        small[name]=assert(all[name])
    end
    run(function(_,_,tick)
        tick(1,snapshot(),function(L)
            assert(L.Player.position().x==1)
            assert(L.SDK.supports("Player.heal") and not L.SDK.supports("Player.ped"))
            assert(not L.Player.vehicle and not L.Vehicle and not L.World)
        end)
    end,nil,{registry=small,restricted=true})

    run(function(r,h,tick,draw)
        local p,v
        local initial=snapshot()
        tick(1,initial,function(L)
            assert(L.SDK.supports("Player.ped") and L.SDK.supports("Vehicle.speed"))
            assert(not L.SDK.supports("Player.heal") and not L.SDK.supports("Player.invincible"))
            assert(not L.SDK.supports("Player.vitals"))
            p,v=assert(L.Player.ped()),assert(L.Player.vehicle())
            assert(L.Player.position().x==1)
            assert(L.Vehicle.speed(v)==10)
            assert(L.World.clock().minute==35)
            assert(L.World.waypoint().x==0 and L.World.waypoint().z==0)
            L.Player.position().x=100
            assert(L.Player.position().x==1)
            expect("STALE_HANDLE",L.Vehicle.speed(p))
        end)
        initial.speed=200
        draw(2,function(L)
            assert(L.Vehicle.speed(v)==10 and L.Player.vehicle()==v and L.Player.ped()==p)
        end)
        tick(3,snapshot({speed=-1,minute=60}),function(L)
            expect("NOT_READY",L.Vehicle.speed(v))
            expect("NOT_READY",L.World.clock())
        end)
        tick(4,snapshot({vehicle=0,driver=false}),function(L)
            assert(L.Player.vehicle()==nil and L.Player.ped()==p)
            expect("STALE_HANDLE",L.Vehicle.speed(v))
        end)
        tick(5,snapshot(),function(L) assert(L.Player.vehicle()~=v) end)
        tick(6,{ped=0,vehicle=0},function(L)
            assert(not L.Player.position() and not L.Player.vehicle() and not L.Player.ped())
            assert(not L.World.waypoint())
        end)
        r.setGrants({"world.read"})
        tick(7,snapshot(),function(L)
            expect("DENIED",L.Player.vehicle())
            assert(L.World.clock().second==50)
        end)
    end,{})

    run(function(_,h,tick,draw)
        local trip,repair,heal
        tick(0,snapshot(),function(L)
            assert(L.SDK.supports("Player.heal") and L.SDK.supports("Player.teleportToWaypoint"))
            assert(not L.SDK.supports("World.advance"))
            expect("UNSUPPORTED",L.Player.heal(1))
            expect("INVALID_ARGUMENT",L.World.slowMotion(0.01))
            expect("INVALID_ARGUMENT",L.World.slowMotion(1.1))
            trip=assert(L.Player.teleportToWaypoint())
            repair=assert(L.Vehicle.repair(L.Player.vehicle()))
            heal=assert(L.Player.heal())
            assert(L.Task.status(trip)=="pending")
        end)
        draw(1,function(L) expect("WRONG_PHASE",L.Player.heal()) end)
        assert(#h.sent==0)
        tick(2,snapshot())
        assert(#h.sent==3 and h.sent[1].operation=="Player.teleportToWaypoint")
        assert(h.sent[2].operation=="Vehicle.repair" and h.sent[3].operation=="Player.heal")
        assert(h.sent[2].number==nil and h.sent[3].number==nil)
        tick(3,snapshot(),function(L)
            expect("NOT_READY",L.Task.result(trip))
            assert(L.Task.status(repair)=="pending")
        end)
        h.replies[1],h.replies[2],h.replies[3]=true,true,true
        local arrival=snapshot() -- position still lags behind the host confirmation
        arrival.waypointX,arrival.waypointY=nil,nil
        tick(4,arrival,function(L)
            assert(L.Task.result(trip) and L.Task.result(repair) and L.Task.result(heal))
            expect("STALE_HANDLE",L.Task.result(trip))
            expect("NOT_FOUND",L.Player.teleportToWaypoint())
        end)
        tick(5,snapshot({driver=false}),function(L)
            expect("NOT_OWNED",L.Vehicle.repair(L.Player.vehicle()))
            expect("DENIED",L.Player.teleportToWaypoint())
        end)
        tick(6,snapshot({health=0}),function(L) expect("NOT_READY",L.Player.heal()) end)
        assert(#h.sent==3 and not next(h.cancelled) and not next(h.released))
    end)

    run(function(r,h,tick)
        local trip,repair,heal
        tick(0,snapshot(),function(L)
            trip=L.Player.teleportToWaypoint()
            repair=L.Vehicle.repair(L.Player.vehicle())
            heal=L.Player.heal()
            assert(L.Task.cancel(heal))
        end)
        tick(1,snapshot({waypointX=20,vehicle=13}),function(L)
            expect("STALE_HANDLE",L.Task.result(trip))
            expect("STALE_HANDLE",L.Task.result(repair))
            expect("CANCELLED",L.Task.result(heal))
            trip=L.Player.teleportToWaypoint()
            repair=L.Vehicle.repair(L.Player.vehicle())
        end)
        assert(#h.sent==0)
        tick(2,snapshot({waypointX=20,vehicle=13}))
        tick(3,snapshot({waypointX=21,vehicle=13,driver=false}),function(L)
            expect("CONFLICT",L.Task.result(trip))
            expect("NOT_OWNED",L.Task.result(repair))
            heal=L.Player.heal()
        end)
        assert(h.cancelled[1] and h.cancelled[2])
        tick(4,snapshot())
        r.setGrants({"player.teleport"})
        assert(h.cancelled[3])
        tick(5,snapshot({vehicle=0,driver=false}),function(L)
            expect("DENIED",L.Task.result(heal))
            trip=assert(L.Player.teleportToWaypoint())
        end)
        tick(10,snapshot({vehicle=0,driver=false}))
        tick(2505,snapshot({vehicle=0,driver=false}),function(L)
            expect("TIMEOUT",L.Task.result(trip))
            trip=assert(L.Player.teleportToWaypoint())
        end)
        assert(h.cancelled[4])
        tick(2506,snapshot({vehicle=0,driver=false}))
        r.suspend()
        assert(h.cancelled[5])
        r.resume()
        tick(2510,snapshot(),function(L)
            expect("CANCELLED",L.Task.result(trip))
            trip=L.Player.teleportToWaypoint()
        end)
        tick(2520,snapshot())
        local missing=snapshot()
        missing.waypointX,missing.waypointY=nil,nil
        tick(2530,missing,function(L) expect("CONFLICT",L.Task.result(trip)) end)
        assert(h.cancelled[6])
    end)

    run(function(r,h,tick)
        local move,shield,active,repair
        tick(0,snapshot(),function(L)
            move=L.Player.teleportToWaypoint()
            shield=L.Player.invincible()
        end)
        tick(1,snapshot({waypointX=1}),function(L)
            expect("CONFLICT",L.Task.result(move))
            repair=L.Vehicle.repair(L.Player.vehicle())
        end)
        assert(#h.sent==1 and h.sent[1].operation=="Player.invincible")
        h.replies[1]=true
        tick(2,snapshot(),function(L)
            active=L.Task.result(shield)
            assert(L.Lease.active(active))
            move=L.Player.teleportToWaypoint()
        end)
        tick(3,snapshot())
        tick(4,snapshot({health=0}),function(L)
            assert(not L.Lease.active(active))
            expect("NOT_READY",L.Task.result(repair))
            expect("NOT_READY",L.Task.result(move))
        end)
        assert(h.released[1] and h.cancelled[2] and h.cancelled[3])
        tick(5,snapshot(),function(L) shield=L.Player.suppressRagdoll() end)
        tick(6,snapshot())
        h.replies[4]=true
        tick(7,snapshot())
        -- No one consumed this successful result. Suspension must restore it too.
        r.suspend()
        assert(h.released[4])
        r.resume()
    end)

    local ended=run(function(r,h,tick)
        local a,b,c,left,right,time,heal
        tick(0,snapshot(),function(L)
            a,b,c=L.Player.invincible(),L.Player.suppressRagdoll(),L.World.slowMotion(0.2)
        end)
        tick(1,snapshot())
        assert(h.sent[3].number==0.2)
        h.replies[1],h.replies[2],h.replies[3]=true,true,true
        tick(2,snapshot(),function(L)
            left,right,time=L.Task.result(a),L.Task.result(b),L.Task.result(c)
            assert(L.Lease.active(left) and L.Lease.active(right) and L.Lease.active(time))
            expect("INVALID_ARGUMENT",L.Lease.active(left,"Blip"))
            expect("INVALID_ARGUMENT",L.Lease.release(left,"Blip"))
            expect("INVALID_ARGUMENT",L.Lease.release(left,"Play"))
            expect("INVALID_ARGUMENT",L.Lease.release(left,"player"))
            expect("INVALID_ARGUMENT",L.Lease.release(left,"Player.invincible"))
            assert(L.Lease.active(left,"Player") and not h.released[1])
            assert(L.Lease.release(left,"Player") and not L.Lease.release(left))
        end)
        assert(h.released[1] and not h.released[2])
        r.setGrants({"world.time","player.health"})
        assert(h.released[2] and not h.released[3])
        tick(3,snapshot({ped=8}),function(L)
            assert(not L.Lease.active(right) and not L.Lease.active(time))
            a=L.World.slowMotion(0.5)
            b=L.World.slowMotion(0.75)
        end)
        assert(h.released[3])
        tick(4,snapshot({ped=8}))
        h.replies[4],h.replies[5]=true,true
        tick(5,snapshot({ped=8}),function(L)
            assert(L.Lease.active(L.Task.result(a)))
            expect("CONFLICT",L.Task.result(b))
            heal=L.Player.heal()
        end)
        assert(h.released[5])
        tick(6,snapshot({ped=8}))
        assert(not h.cancelled[6])
    end)
    assert(ended.released[4] and ended.cancelled[6])

    run(function(_,h,tick)
        local task
        tick(0,snapshot(),function(L) task=L.Player.heal() end)
        h.reject="BUSY"
        tick(1,snapshot(),function(L)
            expect("BUSY",L.Task.result(task))
            task=L.Player.heal()
        end)
        h.reject=nil
        tick(2,snapshot())
        h.replies[1]="UNSUPPORTED"
        tick(3,snapshot(),function(L)
            expect("UNSUPPORTED",L.Task.result(task))
            task=L.Player.heal()
        end)
        tick(4,snapshot())
        h.replies[2]="unknown host message"
        tick(5,snapshot(),function(L)
            expect("INTERNAL",L.Task.result(task))
            task=L.Player.heal()
        end)
        tick(6,snapshot())
        tick(7,snapshot({ped=8}),function(L) expect("STALE_HANDLE",L.Task.result(task)) end)
        assert(h.cancelled[3] and not h.cancelled[1] and not h.cancelled[2])
    end)
end

