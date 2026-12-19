-- Clock v1 host protocol with synthetic samples and explicit acknowledgements.
return function(new)
    local grants={"world.read","world.time"}
    local function expect(code,value,err)
        assert(value==nil and err and err.code==code,"Expected "..code..", got "..tostring(err and err.code))
    end
    local function snapshot(changes)
        local s={ped=1,health=90,maxHealth=100,vehicle=0,hour=23,minute=59,second=59}
        for key,value in pairs(changes or {}) do s[key]=value end
        return s
    end
    local function fake()
        local h={advanceClock=true,attempts=0,sent={},pending={},polls={},cancelled={}}
        function h.submit(name,value)
            assert(name=="World.advance" and value%1==0 and value>=1 and value<=86400)
            h.attempts=h.attempts+1
            if h.reject then return nil,h.reject end
            local id=100+#h.sent+1
            h.sent[#h.sent+1]=value
            h.pending[id]=true
            return id
        end
        function h.poll(id)
            assert(h.pending[id],"Poll after cancellation or completion")
            h.polls[id]=(h.polls[id] or 0)+1
            if h.reply==nil then return nil end
            h.pending[id]=nil
            if h.reply==true then return true end
            return nil,h.reply
        end
        function h.cancel(id)
            assert(h.pending[id] and not h.cancelled[id],"Unexpected cancellation")
            h.pending[id]=nil
            h.cancelled[id]=true
        end
        -- Advancing time is a one-shot action. No host.release is required.
        return h
    end
    local function instance(h,enabled,profile)
        local r=new(grants,{simulated=false,story=h,advanceClock=profile})
        local action
        local started,err=r.start(function(L)
            assert(L.SDK.supports("World.advance")==enabled)
            assert((L.World.advance~=nil)==enabled)
            assert(L.SDK.supports("World.clock") and not L.SDK.supports("World.clockAt"))
            if not enabled then return end
            expect("WRONG_PHASE",L.World.advance(60))
            L.Events.onTick(function() if action then action(L) end end)
            L.Events.onDraw(function() expect("WRONG_PHASE",L.World.advance(60)) end)
        end)
        assert(started,err)
        local function tick(time,changes,fn)
            action=fn
            local success,fault=r.tick(time,snapshot(changes))
            assert(success,fault)
            r.draw(time,1920,1080)
            assert(r.state=="running")
        end
        local function stop()
            assert(r.stop() and not next(h.pending) and not next(r.config.owners))
            for _,e in ipairs(r.events) do assert(e.kind~="cleanupError") end
        end
        return r,tick,stop
    end

    -- Both sides must opt in and the entire request protocol must be present.
    for _,field in ipairs({"advanceClock","submit","poll","cancel"}) do
        local h=fake()
        h[field]=nil
        local _,_,stop=instance(h,false)
        stop()
    end
    local inactive=fake()
    inactive.advanceClock=1
    local _,_,stopInactive=instance(inactive,false)
    stopInactive()
    local _,_,stopProfile=instance(fake(),false,false)
    stopProfile()

    local h=fake()
    local _,tick,stop=instance(h,true)
    local task
    local function submit(L) task=assert(L.World.advance(60)) end
    local function pending(L)
        assert(L.Task.status(task)=="pending")
        expect("NOT_READY",L.Task.result(task))
    end
    tick(0,{ped=0},function(L) expect("NOT_READY",L.World.advance(1)) end)
    tick(1,{health=0},function(L) expect("NOT_READY",L.World.advance(1)) end)
    tick(2,nil,function(L)
        for _,n in ipairs({-1,0,1.5,86401,math.huge,"60"}) do
            expect("INVALID_ARGUMENT",L.World.advance(n))
        end
        expect("INVALID_ARGUMENT",L.World.advance())
        expect("INVALID_ARGUMENT",L.World.advance(1,2))
        task=assert(L.World.advance(86400))
        pending(L)
    end)
    assert(h.attempts==0)
    tick(3,{vehicle=5,driver=false,seat=1},pending)
    assert(h.sent[1]==86400 and not next(h.polls))
    tick(4,{vehicle=6,driver=true,seat=0},pending)
    tick(5,{vehicle=0},pending)
    assert(h.polls[101]==2 and h.attempts==1)
    h.reply=true
    tick(6,nil,function(L)
        assert(L.Task.result(task)==true)
        expect("STALE_HANDLE",L.Task.result(task))
        assert(L.World.clock().hour==23)
        task=assert(L.World.advance(1))
    end)
    tick(7,nil,pending)
    tick(8,nil,function(L)
        assert(L.Task.result(task)==true)
        -- Acknowledgement does not synthesize a replacement clock snapshot.
        assert(L.World.clock().second==59)
    end)
    tick(9,{hour=0,minute=0,second=0},function(L) assert(L.World.clock().second==0) end)
    assert(h.sent[2]==1 and h.attempts==2 and h.polls[101]==3 and h.polls[102]==1)
    assert(not next(h.cancelled))

    h.reject,h.reply="CONFLICT",nil
    tick(10,nil,submit)
    tick(11,nil,function(L) expect("CONFLICT",L.Task.result(task)) end)
    h.reject=nil
    tick(12,nil,submit)
    tick(13,nil,pending)
    h.reply="CONFLICT"
    tick(14,nil,function(L)
        expect("CONFLICT",L.Task.result(task))
        submit(L)
        assert(L.Task.cancel(task))
    end)
    tick(15,nil,function(L) expect("CANCELLED",L.Task.result(task)) end)
    assert(h.attempts==4 and #h.sent==3 and not next(h.cancelled))
    stop()

    -- The adapter cancels accepted work once. A late reply cannot revive it.
    for _,reason in ipairs({"timeout","pause","stop","grant","replace","lost","dead","cancel"}) do
        local host=fake()
        local runtime,step,finish=instance(host,true)
        step(0,nil,submit)
        step(1,nil,pending)
        assert(host.sent[1]==60 and host.pending[101])
        local code,changes,time="CANCELLED",nil,3
        if reason=="timeout" then
            step(4999,nil,pending)
            code,time="TIMEOUT",5000
        elseif reason=="pause" then
            assert(runtime.suspend() and runtime.resume())
        elseif reason=="grant" then
            runtime.setGrants({"world.read"})
            code="DENIED"
        elseif reason=="replace" or reason=="lost" then
            code,changes="STALE_HANDLE",{ped=reason=="replace" and 2 or 0}
        elseif reason=="dead" then
            code,changes="NOT_READY",{health=0}
        elseif reason=="cancel" then
            step(2,nil,function(L) assert(L.Task.cancel(task)) end)
        end
        host.reply=true
        if reason~="stop" then
            step(time,changes,function(L)
                expect(code,L.Task.result(task))
                if reason=="grant" then expect("DENIED",L.World.advance(60)) end
            end)
            step(time+1)
        end
        finish()
        assert(host.cancelled[101] and host.attempts==1)
    end

    local unsent=fake()
    local _,before,finish=instance(unsent,true)
    before(0,nil,submit)
    before(1,{ped=2},function(L) expect("STALE_HANDLE",L.Task.result(task)) end)
    assert(unsent.attempts==0 and not next(unsent.cancelled))
    finish()
end
