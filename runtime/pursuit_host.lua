-- Trusted story adapter. Share one authority across packages observing the same world.
-- The driver owns compare-and-restore and must positively authorize ordinary play.
-- No driver operation, private receipt or actor identity is exported to a package.
return function(driver)
    for _,key in ipairs({"read","limit","restore","clear"}) do
        assert(type(driver[key])=="function","Incomplete pursuit driver")
    end
    local owner,dirty
    local function integer(value,max)
        return type(value)=="number" and value>=0 and value<=max and value%1==0
    end
    local function revision(value)
        return integer(value,9007199254740991) and value>0
    end
    local function probe(R)
        local s=R.snapshot
        if not revision(s.ped) or not R.finite(s.health) or s.health<=0 then return nil,"NOT_READY" end
        local ok,v=pcall(driver.read)
        if not ok or type(v)~="table" or v.ped~=s.ped then return nil,"NOT_READY" end
        if v.mission==true or v.ordinary==false then return nil,"DENIED" end
        if v.mission~=false or v.ordinary~=true or v.control~=true or
           not revision(v.revision) or not revision(v.incident) or
           not integer(v.level,6) or not integer(v.maximum,6) then return nil,"NOT_READY" end
        if v.blocked==true then return nil,"CONFLICT" end
        if v.blocked~=false then return nil,"NOT_READY" end
        return v
    end

    local function restore(receipt)
        if owner~=receipt then return end
        -- A foreign change consumes the receipt without writing. A transient failure
        -- leaves the world locked until the trusted driver confirms cleanup.
        local ok,done=pcall(driver.restore,receipt)
        if ok and done==true then owner,dirty=nil,nil
        else dirty=true end
    end
    local function retry()
        if dirty then restore(owner) end
        return not dirty
    end
    local function failure(code)
        if code=="NOT_READY" or code=="DENIED" or code=="CONFLICT" or code=="STALE_HANDLE" then
            return code
        end
        return "INTERNAL"
    end
    local function install(R,commands)
        local lease,ownedRevision,ownedActor,ownedMaximum
        R.hook("beforeTick",function()
            retry()
            if lease then
                local v=probe(R)
                if not v or v.ped~=ownedActor or v.revision~=ownedRevision or v.maximum~=ownedMaximum then
                    R.release(lease)
                end
            end
        end)
        local function prepare(limit,args)
            local target=args[1]
            if limit and not integer(target,6) then return R.fail("INVALID_ARGUMENT") end
            local sample,err=probe(R)
            if not sample then return R.fail(err) end
            if dirty or (limit and owner) then return R.fail("CONFLICT") end
            if limit and target>sample.maximum then return R.fail("INVALID_ARGUMENT") end
            -- Capture scalars. A driver may reuse its record on the next observation.
            local actor,base,version,incident=sample.ped,sample.maximum,sample.revision,sample.incident
            local function poll()
                if R.snapshot.ped~=actor then return R.fail("STALE_HANDLE") end
                local now,reason=probe(R)
                if not now then return R.fail(reason) end
                if dirty or now.revision~=version or now.maximum~=base then return R.fail("CONFLICT") end
                if not limit then
                    if now.incident~=incident then return R.fail("CONFLICT") end
                    local ok,done,code=pcall(driver.clear,actor,version,incident)
                    if not ok then return R.fail("INTERNAL") end
                    if done~=true then return R.fail(failure(code)) end
                    local after,why=probe(R)
                    if not after then return R.fail(why) end
                    if after.revision~=version or after.maximum~=base then return R.fail("CONFLICT") end
                    if after.level~=0 then return R.fail("NOT_READY") end
                    return true
                end
                if owner then return R.fail("CONFLICT") end
                local receipt={}
                owner=receipt
                local ok,newVersion,code=pcall(driver.limit,actor,version,target,receipt)
                if not ok or not revision(newVersion) or newVersion==version then
                    restore(receipt)
                    return R.fail(ok and failure(code) or "INTERNAL")
                end
                local after,why=probe(R)
                if not after or after.revision~=newVersion or after.maximum~=target then
                    restore(receipt)
                    return R.fail(why or "CONFLICT")
                end
                local token,problem=R.lease("story.Player.limitWanted",function()
                    lease=nil
                    restore(receipt)
                end)
                if not token then
                    restore(receipt)
                    return nil,problem
                end
                lease,ownedRevision,ownedActor,ownedMaximum=token,newVersion,actor,target
                return token
            end
            return {poll=poll,timeoutMs=2500}
        end
        for _,name in ipairs({"Player.limitWanted","Player.clearPursuit"}) do
            if R.config.registry[name] then
                local limit=name=="Player.limitWanted"
                commands[name]=function(args) return prepare(limit,args) end
            end
        end
    end
    return install,retry
end
