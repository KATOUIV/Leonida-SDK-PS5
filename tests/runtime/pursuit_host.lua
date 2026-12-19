-- Two independent runtimes share an ordinary-play authority and opaque receipts.
return function(new,authority)
    local grants={"player.read","player.wanted"}
    local w={ped=1,control=true,ordinary=true,mission=false,blocked=false,level=4,
             maximum=5,exact=941,revision=1,incident=1}
    local calls,clears,restores=0,0,0
    local saved={}
    local driver={}
    function driver.read() return w end
    function driver.limit(actor,revision,target,receipt)
        assert(actor==w.ped and revision==w.revision and w.ordinary and not w.mission)
        calls=calls+1
        if w.reject then return nil,"CONFLICT" end
        w.revision=w.revision+1
        saved[receipt]={revision=w.revision,maximum=w.maximum,exact=w.exact}
        w.maximum,w.exact=target,target*100
        if w.raise then error("driver detail") end
        if w.mismatch then w.maximum=target+1 end
        return w.revision
    end
    function driver.restore(receipt)
        if w.transient then return false end
        local prior=saved[receipt]
        saved[receipt]=nil
        if prior and prior.revision==w.revision then
            restores=restores+1
            w.revision=w.revision+1
            w.maximum,w.exact=prior.maximum,prior.exact
        end
        return true
    end
    function driver.clear(actor,revision,incident)
        assert(actor==w.ped and revision==w.revision and incident==w.incident)
        clears=clears+1
        if not w.mismatch then w.level=0 end
        return true
    end
    local install,retry=authority(driver)
    local function expect(code,value,err)
        assert(value==nil and err and err.code==code,"Expected "..code..", got "..tostring(err and err.code))
    end
    local function instance(enabled)
        local cfg={simulated=false,story={}}
        if enabled~=false then cfg.story.pursuit=install end
        local r=new(grants,cfg)
        local callback
        assert(r.start(function(L)
            assert(L.SDK.supports("Player.limitWanted")==(enabled~=false))
            assert(L.SDK.supports("Player.clearPursuit")==(enabled~=false))
            L.Events.onTick(function() if callback then callback(L) end end)
        end))
        local function step(fn,delta)
            callback=fn
            local ok,err=r.tick(r.time+(delta or 16),{ped=w.ped,vehicle=0,health=100,
                                                     wanted=w.level,maxWanted=w.maximum})
            if not ok then
                for _,e in ipairs(r.events) do
                    if e.kind=="fault" then error(e.data.message) end
                end
            end
            assert(ok,err)
            assert(r.state=="running")
        end
        return r,step
    end
    local old=instance(false)
    assert(old.stop("stopped"))
    local a,step=instance()
    local b,other=instance()
    local function refused(code)
        step(function(L)
            expect(code,L.Player.limitWanted(1))
            expect(code,L.Player.clearPursuit())
        end)
    end
    for _,field in ipairs({"control","mission","ordinary","maximum","level","revision","incident","blocked"}) do
        local savedField=w[field]
        w[field]=nil
        refused("NOT_READY")
        w[field]=savedField
    end
    w.ordinary=false refused("DENIED") w.ordinary=true
    w.mission=true refused("DENIED") w.mission=false
    w.blocked=true refused("CONFLICT") w.blocked=false
    a.setGrants({"player.read"}) refused("DENIED") a.setGrants(grants)
    local job,second,token
    local function request(L) job=assert(L.Player.limitWanted(1)) end
    local function collect(L) token=assert(L.Task.result(job)) end
    local function failed(code)
        return function(L) expect(code,L.Task.result(job)) end
    end
    step(function(L)
        for _,n in ipairs({-1,1.5,6,7}) do expect("INVALID_ARGUMENT",L.Player.limitWanted(n)) end
        request(L)
        assert(L.Task.cancel(job))
    end)
    step(request)
    w.mission=true
    step(failed("DENIED"))
    w.mission=false
    step(request)
    w.ped=2
    step(failed("STALE_HANDLE"))
    step(request)
    step(failed("TIMEOUT"),2500)
    assert(calls==0 and clears==0)
    step(request)
    other(function(L) second=assert(L.Player.limitWanted(0)) end)
    step(collect)
    other(function(L)
        expect("CONFLICT",L.Task.result(second))
        expect("CONFLICT",L.Player.limitWanted(0))
    end)
    assert(calls==1 and w.maximum==1 and w.level==4)
    local function clear(L) job=assert(L.Player.clearPursuit()) end
    step(clear)
    w.incident=2
    step(failed("CONFLICT"))
    assert(clears==0)
    step(clear)
    step(function(L)
        assert(L.Task.result(job)==true and L.Lease.active(token))
        assert(L.Lease.release(token) and not L.Lease.release(token))
    end)
    assert(w.level==0 and clears==1 and restores==1 and w.exact==941)
    w.level=2
    w.mismatch=true
    step(clear) step(failed("NOT_READY"))
    step(request) step(failed("CONFLICT"))
    w.mismatch=false
    assert(w.maximum==5 and w.exact==941)
    w.raise=true step(request) step(failed("INTERNAL")) w.raise=false
    w.reject=true step(request) step(failed("CONFLICT")) w.reject=false
    assert(w.maximum==5 and w.exact==941)
    -- Same visible limit, different owner and underlying value.
    step(request) step(collect)
    w.revision,w.exact=w.revision+1,176
    step(function(L) assert(not L.Lease.active(token)) end)
    assert(w.maximum==1 and w.exact==176 and not next(saved))
    local function cap(L) job=assert(L.Player.limitWanted(0)) end
    step(cap) step(collect)
    w.ordinary=false step() w.ordinary=true
    assert(w.exact==176)
    step(cap) step(collect)
    a.setGrants({"player.read"})
    assert(w.exact==176)
    a.setGrants(grants)
    step(cap) step(collect)
    assert(a.suspend() and w.exact==176 and a.resume())
    step(cap) step(collect)
    w.transient=true
    assert(a.stop("stopped") and w.maximum==0)
    assert(not retry())
    other(function(L) expect("CONFLICT",L.Player.limitWanted(0)) end)
    w.transient=false
    assert(retry() and w.exact==176 and w.maximum==1)
    other(cap) other(collect)
    assert(b.stop("stopped") and w.exact==176 and not next(saved))
end
