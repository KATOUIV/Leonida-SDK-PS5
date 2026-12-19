-- The normal queue, host layout and compact path must deliver the same labels.
return function(new)
    local grants={"graphics.draw","hud.notify"}
    local area={x=22,y=34,width=360,height=320}
    local tiny={x=22,y=34,width=359,height=320}
    local notice=string.rep("🌐",160)
    local prompt="x"..string.rep("\u{301}",95)
    local owner="org.test."..string.rep("k",119)
    local display=owner:sub(1,18).."..."..owner:sub(-23)
    local expected
    for _,compact in ipairs({false,true}) do
        local r=new(grants,{id=owner,compactHud=compact})
        local handle,a,b
        local count
        assert(r.start(function(L)
            L.Events.onTick(function(t)
                if t.sequence==1 then
                    a=assert(L.HUD.notify(notice,"warning",1000))
                    b=assert(L.HUD.prompt(prompt))
                elseif t.sequence==2 then
                    assert(L.Task.result(a))
                    handle=assert(L.Task.result(b))
                elseif t.sequence==4 then
                    assert(L.Lease.release(handle))
                end
            end)
            L.Events.onDraw(function()
                -- Geometry and layer are reset here but the same counters apply.
                count=L.Graphics.usage().commands
                L.Draw.rect({x=0,y=0,width=8,height=8},{r=5,g=8,b=9,a=255},1)
            end)
        end))
        local function tick(time,safe)
            assert(r.tick(time,{safeArea=safe}))
        end
        local function draw(time)
            local cmds=r.draw(time,1920,1080)
            assert(r.state=="running" and #cmds==count+1)
            assert(cmds[1].layer==0 and cmds[1].rect.x==0 and cmds[1].rect.y==0)
            return cmds
        end
        tick(0,area)
        assert(#draw(0)==1)
        tick(1,tiny)
        assert(#draw(3000)==1) -- no first presentation until there is room
        tick(4000,area)
        local labels={}
        local ids,warning,tip=0,0,0
        for i,c in ipairs(draw(4000)) do
            if i>1 then
                assert(c.layer==127)
                local p=c.rect or c.position
                assert(p.x>=area.x and p.y>=area.y and p.x+(p.width or 0)<=area.x+area.width
                    and p.y+(p.height or 0)<=area.y+area.height)
                if c.op=="text" then
                    assert(#c.text<=79 and utf8.len(c.text) and c.style.size>=4)
                    if c.text==display then ids=ids+1
                    elseif c.text=="WARNING" then warning=warning+1
                    elseif c.text=="PROMPT" then tip=tip+1
                    elseif c.text~="!" and c.text~="?" then labels[#labels+1]=c.text end
                end
            end
        end
        assert(ids==2 and warning==1 and tip==1 and table.concat(labels)==prompt..notice)
        if expected then assert(expected==count) end
        expected=count
        assert(#draw(4999)==expected+1)
        assert(#draw(5000)<expected and count>0)
        tick(5100,area)
        assert(#draw(5100)==1)
        r.stop()
    end

    -- The built-in layer gets ordinary slots even when an author fills the HUD.
    local r=new(grants)
    local calls
    assert(r.start(function(L)
        L.Events.onTick(function(t)
            if t.sequence==1 then assert(L.HUD.notify("Saved","success")) end
        end)
        L.Events.onDraw(function()
            calls=0
            L.Draw.opacity(0.1)
            for _=1,72 do
                local _,problem=L.Draw.rect({x=5,y=5,width=1,height=1},{r=0,g=0,b=0,a=255})
                if problem then assert(problem.code=="LIMIT") else calls=calls+1 end
            end
        end)
    end))
    assert(r.tick(0,{}))
    assert(r.tick(1,{}))
    local frame=r.draw(1,1920,1080)
    assert(#frame==72 and calls==64)
    assert(frame[1].opacity==0.1 and frame[72].opacity==1 and frame[72].layer==127)
    r.setGrants({"graphics.draw"})
    assert(#r.draw(2,1920,1080)==72 and calls==72)
    r.stop()
end
