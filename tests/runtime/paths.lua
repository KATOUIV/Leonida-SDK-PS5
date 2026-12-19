-- The preview and compact renderer must agree on batch boundaries and budgets.
return function(new)
    local function ok(_,err) assert(not err,err and err.code) end
    local function invalid(_,err) assert(err and err.code=="INVALID_ARGUMENT") end
    for _,compact in ipairs({true,false}) do
        local r=new({"graphics.draw"},{compactHud=compact})
        assert(r.start(function(L)
            local D,p,c=L.Draw,L.Math.vec2,L.Color.hex("#76FFCE")
            assert(L.SDK.supports("Draw.arc") and L.SDK.supports("Draw.polygon"))
            local function ring(n,step)
                local pts={}
                for i=0,n-1 do
                    local a=i*step*math.pi*2/n
                    pts[i+1]=p(100+80*math.cos(a),100+80*math.sin(a))
                end
                return pts
            end
            local polygon=ring(256,-1)
            L.Events.onDraw(function()
                invalid(D.polygon(ring(5,2),c))
                invalid(D.polygon(ring(9,-2),c))
                invalid(D.polygon({p(0,0),p(1,1),p(2,2),p(0,3)},c))
                invalid(D.polygon({p(0,0),p(1,1),p(2,0),p(0,0),p(1,1),p(2,0)},c))
                invalid(D.polyline({p(1,1),p(4,4),p(4,4)},c))
                invalid(D.arc(p(10,10),2,0,-361,c))
                ok(D.arc(p(10,10),2,0,0,c))
                ok(D.push())
                ok(D.translate(p(30,40)))
                ok(D.scale(2))
                invalid(D.line(p(1,1),p(800,900),c,129))
                invalid(D.line(p(1,1),p(8200,900),c))
                local a=p(1,2)
                ok(D.line(a,p(21,11),c,2))
                a.x=999
                ok(D.arc(p(40,40),30,90,-360,c,3))
                ok(D.polygon(polygon,c))
                ok(D.polyline(polygon,c,1,true))
                ok(D.clip(L.Math.rect(0,0,20,20)))
                ok(D.arc(p(10,10),10,0,360,c,2))
                ok(D.pop())
                local before=L.Graphics.usage()
                assert(before.commands==70)
                local _,err=D.arc(p(40,40),30,0,181,c)
                assert(err and err.code=="LIMIT" and L.Graphics.usage().points==before.points)
                ok(D.polyline({p(1,2),p(1,12),p(2,12)},c))
                assert(L.Graphics.usage().commands==72)
            end)
        end))
        assert(r.tick(0,{}))
        local items=r.draw(0,1920,1080)
        for _,e in ipairs(r.events) do if e.kind=="fault" then error(e.data.message) end end
        assert(#items==68 and items[67].op=="rect" and items[68].op=="rect")
        local line=items[1]
        assert(line.op=="polyline" and line.closed==false and line.width==(compact and 4 or 2))
        assert(line.points[1].x==(compact and 32 or 1))
        assert(items[2].points[1].y==(compact and 180 or 70))
        assert(items[2].points[1].y==items[5].points[10].y)
        local function same(a,b) assert(a.x==b.x and a.y==b.y) end
        for i=6,66 do
            local pts=items[i].points
            assert(#pts<=10)
            if i<=37 then
                assert(items[i].op=="polygon")
                same(pts[1],items[6].points[1])
            end
            if i~=6 and i~=38 then same(pts[i<=37 and 2 or 1],items[i-1].points[10]) end
        end
        local last=items[66].points
        same(last[#last],items[38].points[1])
        r.stop()
    end
end
