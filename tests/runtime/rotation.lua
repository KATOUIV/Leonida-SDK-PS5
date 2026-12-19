-- Canvas v6. Compare projected coordinates regardless of where a host
-- applies the transform. Compact commands must be ready to paint directly.
return function(new)
    local function ok(_,err) assert(not err,err and err.code) end
    local function rejects(code,value,err)
        assert(value==nil and err and err.code==code,"Expected "..code)
    end
    local function near(actual,expected)
        assert(math.abs(actual-expected)<1e-7,tostring(actual).." differs from "..tostring(expected))
    end
    local function p(x,y) return {x=x,y=y} end
    local function box(x,y,w,h) return {x=x,y=y,width=w,height=h} end
    local function screen(d,v)
        local t=d.transform
        if not t then return v.x,v.y end
        return t.a*v.x+t.c*v.y+t.tx,t.b*v.x+t.d*v.y+t.ty
    end
    local function vertex(d,i,x,y)
        local u,v=screen(d,d.points[i])
        near(u,x)
        near(v,y)
    end
    local function scale(d)
        local t=d.transform
        return t and math.sqrt(t.a*t.a+t.b*t.b) or 1
    end
    local function stroke(d,n,w)
        assert(d.op=="polyline" and #d.points==n and not d.closed)
        near(d.width*scale(d),w)
    end
    local function bounds(d,x,y,w,h,radius)
        assert(d.op=="rect")
        local u,v=screen(d,d.rect)
        near(u,x)
        near(v,y)
        near(d.rect.width*scale(d),w)
        near(d.rect.height*scale(d),h)
        near((d.radius or 0)*scale(d),radius or 0)
        if d.transform then
            near(d.transform.b,0)
            near(d.transform.c,0)
            assert(d.transform.a>0 and d.transform.d>0)
        end
    end
    local function sameCost(before,after)
        for _,k in ipairs({"commands","points","glyphs","measurements","depth"}) do
            assert(before[k]==after[k],k.." changed after rejection")
        end
    end

    for _,compact in ipairs({true,false}) do
        local r=new({"graphics.draw"},{compactHud=compact})
        assert(r.config.rotation and r.config.paths)
        local draw,D,usage,c,white
        assert(r.start(function(L)
            D,usage=L.Draw,L.Graphics.usage
            c,white=L.Color.hex("#000000"),L.Color.hex("#FFFFFF")
            assert(L.SDK.supports("Draw.rotate"))
            rejects("WRONG_PHASE",D.rotate(90))
            L.Events.onDraw(function() draw() end)
        end))
        assert(r.tick(0,{}))
        local frame=0
        local function render(fn,count)
            draw=fn
            frame=frame+1
            local list=r.draw(frame,1920,1080)
            for _,e in ipairs(r.events) do
                if e.kind=="fault" then error(e.data.message) end
            end
            assert(r.state=="running" and #list==count,"Unexpected command count in frame "..frame)
            for i,d in ipairs(list) do
                assert(d.order==i)
                if compact then assert(d.transform==nil) end
            end
            return list
        end
        local items=render(function()
            local pivot=p(10,20)
            local pts={p(10,20),p(14,20),p(14,25)}
            ok(D.push())
            ok(D.translate(p(100,50)))
            ok(D.scale(2))
            ok(D.rotate(90,pivot))
            local before=usage()
            rejects("UNSUPPORTED",D.text("rotated",pivot,c))
            sameCost(before,usage())
            ok(D.line(pts[1],pts[2],c,2))
            ok(D.polyline(pts,c,1,true))
            ok(D.polygon(pts,c))
            ok(D.rect(box(10,20,4,5),c))
            ok(D.circle(pts[3],3,c))
            ok(D.arc(pivot,4,0,90,c,1))
            assert(pts[1].x==10 and pts[2].y==20 and pts[3].x==14 and pts[3].y==25 and #pts==3)
            assert(pivot.x==10 and pivot.y==20)
            pts[1].x,pts[3].y=999,999
            ok(D.push())
            ok(D.rotate(-90,pivot))
            ok(D.rect(box(10,20,4,5),c))
            ok(D.pop())
            rejects("UNSUPPORTED",D.text("still rotated",pivot,c))
            ok(D.pop())
            ok(D.text("restored",pivot,c))
            assert(usage().depth==0)
        end,8)
        -- Screen coordinates are (160 - 2y, 70 + 2x).
        stroke(items[1],2,4)
        stroke(items[2],4,2)
        assert(items[3].op=="polygon" and #items[3].points==3)
        assert(items[4].op=="polygon" and #items[4].points==4)
        for i=1,4 do
            vertex(items[i],1,120,90)
            vertex(items[i],2,120,98)
            if i>=2 then vertex(items[i],3,110,98) end
        end
        vertex(items[2],4,120,90)
        vertex(items[4],4,110,90)
        bounds(items[5],104,92,12,12,6)
        stroke(items[6],10,2)
        vertex(items[6],1,120,98)
        vertex(items[6],10,112,90)
        bounds(items[7],120,90,8,10)
        assert(items[8].op=="text" and items[8].text=="restored")

        items=render(function()
            for _,angle in ipairs({0,360,37}) do
                ok(D.rotate(angle,p(25,75)))
                if angle==37 then ok(D.rotate(-angle,p(25,75))) end
                ok(D.rect(box(1,2,3,4),c))
                ok(D.text("upright",p(3,4),c))
            end
            ok(D.rotate(180,p(100,100)))
            ok(D.line(p(5,10),p(5,20),c))
            ok(D.polyline({p(5,10),p(5,20),p(15,20)},c,3))
        end,8)
        for i=1,5,2 do
            bounds(items[i],1,2,3,4)
            assert(items[i+1].text=="upright")
        end
        stroke(items[7],2,1)
        vertex(items[7],1,195,190)
        vertex(items[7],2,195,180)
        stroke(items[8],3,3)
        vertex(items[8],1,195,190)
        vertex(items[8],2,195,180)
        vertex(items[8],3,185,180)

        -- Rotate around a translated origin. Verify each strip and corner in screen space.
        local k=math.sqrt(0.5)
        local function diagonal(d,i,x,y)
            vertex(d,i,100+(x-y)*k,100+(x+y)*k)
        end
        local function strip(d,x,y,w,h)
            assert(d.op=="polygon" and #d.points==4)
            diagonal(d,1,x,y)
            diagonal(d,2,x+w,y)
            diagonal(d,3,x+w,y+h)
            diagonal(d,4,x,y+h)
        end
        items=render(function()
            ok(D.translate(p(100,100)))
            ok(D.rotate(45))
            ok(D.outline(box(0,0,80,40),c,3))
            ok(D.gradient(box(0,0,80,40),c,white,"horizontal"))
            ok(D.rect(box(0,0,40,20),c,4))
            ok(D.rect(box(0,0,40,20),c,10))
            ok(D.rect(box(0,0,20,20),c,10))
            ok(D.outline(box(0,0,14,6),c,3))
        end,21)
        strip(items[1],0,0,80,3)
        strip(items[2],0,37,80,3)
        strip(items[3],0,3,3,34)
        strip(items[4],77,3,3,34)
        for i=0,7 do
            local d=items[5+i]
            strip(d,i*10,0,10,40)
            assert(d.color.r==math.floor(i*255/7+0.5))
        end
        -- Reconstruct each fan, excluding its two shared vertices. Count the
        -- distinct corner samples even where adjacent rounded ends meet.
        local function rounded(first,last,w,radius,count)
            local seen={}
            local anchorX,anchorY,prevX,prevY
            for i=first,last do
                local d=items[i]
                assert(d.op=="polygon" and #d.points>=3 and #d.points<=10)
                if i==first then anchorX,anchorY=screen(d,d.points[1])
                else
                    vertex(d,1,anchorX,anchorY)
                    vertex(d,2,prevX,prevY)
                end
                for j=(i==first and 1 or 3),#d.points do
                    local u,v=screen(d,d.points[j])
                    local x,y=(u+v-200)*k,(v-u)*k
                    local dx=math.max(radius-x,0,x-w+radius)
                    local dy=math.max(radius-y,0,y-20+radius)
                    near(dx*dx+dy*dy,radius*radius)
                    for _,q in ipairs(seen) do assert(math.abs(q.x-x)+math.abs(q.y-y)>1e-7) end
                    seen[#seen+1]=p(x,y)
                end
                prevX,prevY=screen(d,d.points[#d.points])
            end
            assert(#seen==count)
        end
        rounded(13,15,40,4,20)
        rounded(16,17,40,10,18)
        rounded(18,19,20,10,16)
        strip(items[20],0,0,14,3)
        strip(items[21],0,3,14,3)

        items=render(function()
            ok(D.push())
            ok(D.clip(box(60,80,100,60)))
            ok(D.translate(p(100,100)))
            ok(D.rotate(45))
            rejects("UNSUPPORTED",D.clip(box(0,0,1,1)))
            -- The first strips fit but later ones cross the fixed lower edge.
            local wide=box(0,0,80,8)
            ok(D.gradient(wide,c,white,"horizontal"))
            ok(D.outline(wide,c,2))
            ok(D.rect(wide,c))
            ok(D.rect(wide,c,3))
            assert(usage().commands==16 and usage().points==76)
            ok(D.rect(box(0,0,10,10),c))
            ok(D.pop())
            ok(D.translate(p(200,20)))
            ok(D.rotate(90))
            ok(D.clip(box(10,20,40,30)))
            ok(D.line(p(20,25),p(40,25),c))
            ok(D.line(p(20,15),p(40,15),c))
            assert(usage().commands==19)
        end,2)
        strip(items[1],0,0,10,10)
        stroke(items[2],2,1)
        vertex(items[2],1,175,40)
        vertex(items[2],2,175,60)

        items=render(function()
            for _,sign in ipairs({1,-1}) do
                ok(D.push())
                ok(D.translate(p(sign*16380,100)))
                ok(D.rotate(90))
                local before=usage()
                rejects("INVALID_ARGUMENT",D.line(p(0,0),p(4,-5*sign),c))
                rejects("INVALID_ARGUMENT",D.line(p(0,0),p(sign*16385-100,1),c))
                rejects("INVALID_ARGUMENT",D.circle(p(0,0),5,c))
                local outside=box(0,sign==1 and -5 or 0,10,5)
                rejects("INVALID_ARGUMENT",D.gradient(outside,c,white,"vertical"))
                rejects("INVALID_ARGUMENT",D.outline(outside,c,1))
                rejects("INVALID_ARGUMENT",D.rect(outside,c))
                sameCost(before,usage())
                ok(D.line(p(0,-4*sign),p(4,-4*sign),c))
                ok(D.pop())
            end
        end,2)
        vertex(items[1],2,16384,104)
        vertex(items[2],2,-16384,104)

        items=render(function()
            local area=box(0,0,40,20)
            for _=1,71 do ok(D.rect(area,c)) end
            ok(D.rotate(45))
            local before=usage()
            rejects("LIMIT",D.gradient(area,c,white))
            rejects("LIMIT",D.outline(area,c,2))
            rejects("LIMIT",D.rect(area,c,4))
            sameCost(before,usage())
            ok(D.rect(area,c))
            rejects("LIMIT",D.rect(area,c))
            assert(usage().commands==72)
        end,72)
        assert(items[71].op=="rect" and items[72].op=="polygon")
        assert(r.stop())
    end
end
