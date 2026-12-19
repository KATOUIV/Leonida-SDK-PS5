-- Compare the simulator with the read-only adapter for the same observations.
return function(new)
    local function expect(code,value,err)
        assert(value==nil and err and err.code==code,"Expected "..code)
    end
    for _,simulated in ipairs({true,false}) do
        local r=new({"player.read","animation.read"},{simulated=simulated,story={}})
        local ped,expected,canRead,previous=nil,nil,true
        local function read(L)
            local p=assert(L.Player.ped())
            if previous then expect("STALE_HANDLE",L.Animation.current(previous,"fullBody")) end
            ped=p
            if not canRead then
                expect("DENIED",L.Animation.current(p,"fullBody"))
                return
            end
            expect("INVALID_ARGUMENT",L.Animation.current(p,"face"))
            local info,err=L.Animation.current(p,"fullBody")
            assert(not err)
            if not expected then assert(info==nil) return end
            assert(info.clip==expected.clip and info.rate==expected.rate)
            assert(info.progress==expected.progress and info.looping==expected.looping)
            assert(not info.private)
            info.progress=99
            assert(L.Animation.current(p,"fullBody").progress==expected.progress)
        end
        assert(r.start(function(L)
            assert(L.SDK.supports("Animation.current") and not L.SDK.supports("Animation.playLocal"))
            local first=assert(L.Catalog.browse("animation"))
            assert(#first.items==32 and #L.Catalog.browse("animation",nil,first.nextCursor).items==8)
            assert(not L.Catalog.find("animation","sim.wave"))
            assert(L.Catalog.find("animation","fitness.pushups").label=="Push-ups")
            local names=L.Native.aliases("Animation.current")
            assert(#names==2 and L.Native.describe(names[1]).capability=="animation.read")
            L.Events.onTick(function() read(L) end)
            L.Events.onDraw(function() read(L) end)
        end))
        local function step(a,known,car,actor)
            expected=known and a or nil
            local sample
            if simulated then
                sample={player={id=actor or "a",animation=a,vehicle=car and "car" or false},vehicles={car={}}}
            else
                sample={ped=actor and 2 or 1,vehicle=car and 5 or 0,animation=a,health=100}
            end
            local ok,err=r.tick(r.time+100,sample)
            assert(ok,err and err.message)
            r.draw(r.time,1920,1080)
            assert(r.state=="running")
        end
        local a={clip="fitness.pushups",progress=0.25,looping=true,rate=1,private="hidden"}
        step(a,true)
        step(nil,false)
        step(a,false,true)
        step({clip="unknown",progress=0,looping=false,rate=1},false)
        step({clip="fitness.pushups",progress=0/0,looping=false,rate=1},false)
        step({clip="fitness.pushups",progress=1,looping="true",rate=1},false)
        step({clip="fitness.pushups",progress=0,looping=false,rate=0},false)
        canRead=false
        r.setGrants({"player.read"})
        step(a,false)
        r.setGrants({"player.read","animation.read"})
        canRead=true
        previous=ped
        step(a,true,false,"b")
        assert(r.stop())
    end
end
