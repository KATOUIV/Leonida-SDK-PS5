-- Notices v1. One FIFO and one prompt per runtime, shared by both adapters.
-- Core already checks strings for valid UTF-8. Also reject unsafe controls,
-- formatting delimiters and messages made entirely of Unicode whitespace.
local function valid(message,limit)
    if #message>4*limit then return false end
    local count,visible=0,false
    for _,c in utf8.codes(message) do
        count=count+1
        if count>limit or c<32 or (c>=127 and c<=159) or c==126 or c==60 or c==62
            or (c>=0xD800 and c<=0xDFFF) or (c>=0x2028 and c<=0x202E)
            or (c>=0x2066 and c<=0x2069) then return false end
        if not (c==32 or c==0xA0 or c==0x1680 or (c>=0x2000 and c<=0x200F)
            or c==0x202F or c==0x205F or c==0x2060 or c==0x3000 or c==0xFEFF) then
            visible=true
        end
    end
    return visible
end

return function(R,commands)
    local queue,promptKey={},{}
    local prompt,lease
    local notices={limit=3,period=10000,pending=0}
    local updates={limit=4,period=1000,pending=0}
    local creation={limit=1,pending=0}
    local function allowed()
        return R.grants["hud.notify"] and R.grants["graphics.draw"]
    end
    local function clear()
        queue={}
        if lease then R.release(lease) end
        prompt,lease=nil,nil
    end
    R.hook("suspend",clear)
    R.hook("stop",clear)
    R.hook("grants",function() if not allowed() then clear() end end)

    -- Reserve at submission but charge only successful commits. The same
    -- cancel hook handles task allocation failure, timeout and explicit cancel.
    local function reserve(window,commit)
        if window.period then
            while window[1] and R.time-window[1]>=window.period do table.remove(window,1) end
        end
        if #window+window.pending>=window.limit then
            return R.fail(window==creation and "CONFLICT" or "LIMIT")
        end
        if window==notices and #queue+window.pending>=window.limit then return R.fail("BUSY") end
        local pending=true
        window.pending=window.pending+1
        local function cancel()
            if pending then window.pending=window.pending-1 end
            pending=false
        end
        local function poll()
            cancel()
            if not allowed() then return R.fail("DENIED") end
            local value,err=commit()
            if value and window.period then window[#window+1]=R.time end
            return value,err
        end
        return {poll=poll,cancel=cancel}
    end

    local function expire(now)
        local head=queue[1]
        if head and head.expiresAt and now>=head.expiresAt then table.remove(queue,1) end
    end
    function R.noticeSnapshot(now)
        expire(now)
        local head=queue[1]
        if head and not head.startedAt then
            -- A delayed first draw or a long gap must not consume unseen items.
            head.startedAt,head.expiresAt=now,now+head.durationMs
        end
        return head,lease and R.active(lease) and prompt or nil
    end

    commands["HUD.notify"]=function(a)
        if not allowed() then return R.fail("DENIED") end
        local duration=a[3] or 3000
        if not valid(a[1],160) or duration<1000 or duration>8000 then return R.fail("INVALID_ARGUMENT") end
        expire(R.time)
        return reserve(notices,function()
            queue[#queue+1]={message=a[1],tone=a[2] or "info",durationMs=duration}
            return true
        end)
    end
    commands["HUD.prompt"]=function(a)
        if not allowed() then return R.fail("DENIED") end
        if not valid(a[1],96) then return R.fail("INVALID_ARGUMENT") end
        if lease and R.active(lease) then return R.fail("CONFLICT") end
        return reserve(creation,function()
            local token,err=R.lease(promptKey,function() prompt,lease=nil,nil end)
            if not token then return nil,err end
            lease,prompt=token,{message=a[1]}
            return token
        end)
    end
    commands["HUD.updatePrompt"]=function(a)
        if not allowed() then return R.fail("DENIED") end
        if not valid(a[2],96) then return R.fail("INVALID_ARGUMENT") end
        if not R.active(a[1]) then return R.fail("STALE_HANDLE") end
        if a[1]~=lease then return R.fail("NOT_OWNED") end
        return reserve(updates,function()
            if a[1]~=lease or not R.active(a[1]) then return R.fail("STALE_HANDLE") end
            prompt.message=a[2]
            return true
        end)
    end
end
