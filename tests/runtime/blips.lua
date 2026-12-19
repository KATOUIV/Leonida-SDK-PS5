-- Only synthetic fixtures and host-owned diagnostic snapshots.
return function(new)
    local owners={}
    local grants={"player.read","vehicle.read","blip.write"}
    local function run(id)
        local r=new(grants,{id=id,owners=owners})
        local action
        assert(r.start(function(L) L.Events.onTick(function() action(L) end) end))
        return r,function(fn,patch,ms)
            action=fn
            local ok,err=r.tick(r.time+(ms or 10),patch or {})
            if not ok then error(tostring(err and err.message or err)) end
        end
    end
    local function denied(code,value,err)
        assert(value==nil and err and err.code==code,"Expected "..code..", got "..tostring(err and err.code))
    end
    local p={x=4,y=1,z=3}
    local function style(name)
        return {icon="flag",label=name,color={r=20,g=80,b=240,a=255}}
    end
    local a,step=run("org.example.one")
    local b,other=run("org.example.two")
    local tasks,leases={},{}
    local target,tracking,staleMove,expired,bTask
    step(function(L)
        target=assert(L.Vehicle.entity(assert(L.Player.vehicle())))
        denied("INVALID_ARGUMENT",L.Blip.place(p,style("bad\194\133label")))
        denied("INVALID_ARGUMENT",L.Blip.place(p,style(string.rep("x",49))))
        denied("INVALID_ARGUMENT",L.Blip.place(p,style("bad\nlabel")))
        denied("INVALID_ARGUMENT",L.Blip.place({x=100001,y=2,z=3},style("far")))
        for i=1,23 do tasks[i]=assert(L.Blip.place(p,style("Site "..i))) end
        local first=assert(L.Blip.track(target,style("Car")))
        denied("LIMIT",L.Blip.place(p,style("Full")))
        denied("LIMIT",L.Blip.track(target,style("Full")))
        assert(L.Task.cancel(first))
        denied("CANCELLED",L.Task.result(first))
        tracking=assert(L.Blip.track(target,style("Car")))
        p.x=5
    end,{player={id="a",vehicle="v"},vehicles={v={position={x=5,y=6,z=0}}},world={waypoint={x=8,y=9,z=2}}})
    assert(#a.mapSnapshot().blips==0)
    step(function(L)
        for i,t in ipairs(tasks) do leases[i]=assert(L.Task.result(t)) end
        leases[24]=assert(L.Task.result(tracking))
        staleMove=assert(L.Blip.move(leases[24],p))
        denied("LIMIT",L.Blip.place(p,style("Full")))
    end)
    local snapshot=a.mapSnapshot()
    assert(#snapshot.blips==24 and snapshot.blips[1].position.x==4)
    snapshot.blips[1].style.label="Spoofed"
    other(function(L)
        denied("NOT_OWNED",L.Blip.move(leases[1],p))
        denied("NOT_OWNED",L.Lease.release(leases[1]))
        denied("NOT_OWNED",L.Blip.restyle(leases[1],style("Stolen")))
        denied("STALE_HANDLE",L.Blip.move({},p))
        bTask=assert(L.Blip.place(p,style("Mine")))
    end)
    other(function(L) assert(L.Task.result(bTask)) end)
    assert(#b.mapSnapshot().blips==1 and a.mapSnapshot().blips[1].style.label=="Site 1")
    step(function(L)
        denied("UNSUPPORTED",L.Task.result(staleMove))
        staleMove=assert(L.Blip.move(leases[1],p))
        assert(L.Lease.release(leases[1]))
        assert(L.Lease.release(leases[1])==false)
        expired=assert(L.Blip.place(p,style("Replacement")))
    end,{vehicles={v={position={x=10,y=7,z=1}}}})
    local after=a.mapSnapshot()
    assert(#after.blips==23 and after.blips[23].position.x==10 and after.waypoint.x==8)
    step(function(L)
        denied("STALE_HANDLE",L.Task.result(staleMove))
        assert(L.Task.result(expired))
        assert(not L.Lease.active(leases[24]))
        expired=assert(L.Blip.place(p,style("Timeout")))
    end,{vehicles={v=false}})
    assert(#a.mapSnapshot().blips==23)
    step(function(L)
        denied("TIMEOUT",L.Task.result(expired))
        expired=assert(L.Blip.place(p,style("Reused")))
    end,nil,5001)
    a.setGrants({})
    assert(#a.mapSnapshot().blips==0 and a.mapSnapshot().waypoint.x==8)
    assert(#b.mapSnapshot().blips==1)
    step(function(L)
        denied("DENIED",L.Task.result(expired))
        denied("DENIED",L.Blip.place(p,style("Denied")))
    end)
    a.setGrants(grants)
    step(function(L)
        for i=1,24 do assert(L.Blip.place(p,style("Restored"))) end
    end)
    step(function() end)
    assert(#a.mapSnapshot().blips==24)
    assert(a.suspend() and a.resume())
    assert(#a.mapSnapshot().blips==0 and #b.mapSnapshot().blips==1)
    local old
    step(function(L) expired=assert(L.Blip.place(p,style("Before reload"))) end)
    step(function(L)
        old=assert(L.Task.result(expired))
        assert(L.Blip.place(p,style("In flight")))
    end)
    assert(#a.mapSnapshot().blips==1)
    assert(a.stop("reload"))
    assert(#a.mapSnapshot().blips==0)
    local c,again=run("org.example.one")
    again(function(L)
        denied("STALE_HANDLE",L.Lease.release(old))
        assert(L.Blip.place(p,style("New generation")))
    end)
    assert(#c.mapSnapshot().blips==0 and #b.mapSnapshot().blips==1)
    again(function() end)
    assert(#c.mapSnapshot().blips==1)
    assert(c.stop() and b.stop() and not next(owners))

    -- Map v1 accepts only a current car for new tracks. The track itself
    -- continues beyond the seat reference, until the car or player is lost.
    local profile=new(grants,{hostProfile="map-v1",canvas=true})
    local edit,track,task,site,car,entity,action
    assert(profile.start(function(L) L.Events.onTick(function() action(L) end) end))
    local function runMap(patch,fn)
        action=fn
        local ok,err=profile.tick(profile.time+10,patch)
        if not ok then error(tostring(err and err.message or err)) end
    end
    runMap({player={id="a",vehicle="v"},vehicles={v={position={x=2,y=5,z=0}}}},function(L)
        local s=style("Site")
        for _,name in ipairs({"~","<>","Café"}) do denied("UNSUPPORTED",L.Blip.place(p,style(name))) end
        s.nearbyOnly=true
        denied("UNSUPPORTED",L.Blip.place(p,s))
        s.nearbyOnly,s.color.a=false,140
        denied("UNSUPPORTED",L.Blip.place(p,s))
        car=assert(L.Player.vehicle())
        entity=assert(L.Vehicle.entity(car))
        track=assert(L.Blip.track(entity,style("Car")))
        task=assert(L.Blip.place(p,style("Site")))
    end)
    runMap({player={vehicle=false}},function(L)
        denied("STALE_HANDLE",L.Vehicle.entity(car))
        denied("STALE_HANDLE",L.Blip.track(entity,style("Lost seat")))
        track=assert(L.Task.result(track))
        site=assert(L.Task.result(task))
        denied("UNSUPPORTED",L.Blip.move(track,p))
        denied("UNSUPPORTED",L.Blip.restyle(site,style("~")))
        edit=assert(L.Blip.move(site,p))
        denied("BUSY",L.Blip.restyle(site,style("New site")))
        assert(L.Task.cancel(edit))
        edit=assert(L.Blip.restyle(site,style("New site")))
    end)
    runMap({vehicles={v={position={x=81,y=17,z=1}}}},function(L)
        assert(L.Task.result(edit) and L.Lease.active(track))
    end)
    local frame=profile.mapSnapshot()
    assert(frame.blips[1].position.x==81 and frame.blips[2].style.label=="New site")
    runMap({player={id="b"}},function(L) assert(not L.Lease.active(track) and not L.Lease.active(site)) end)
    assert(#profile.mapSnapshot().blips==0 and profile.stop())
end
