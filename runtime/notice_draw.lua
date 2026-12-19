-- Shared Canvas commands, before the author's draw callbacks.
return function(R,reset,cells)
    local D=R.L.Draw
    local box,text,layer,circle,line=D.rect,D.text,D.layer,D.circle,D.polyline
    local safe=R.L.Graphics.safeArea
    local function color(r,g,b,a) return {r=r,g=g,b=b,a=a or 255} end
    local ink=color(16,25,43,248)
    local white=color(248,250,255)
    local muted=color(169,185,208)
    local rail=color(60,77,102)
    local themes={
        info={title="INFO",symbol="i",tint=color(113,200,255)},
        success={title="SUCCESS",tint=color(89,229,178)},
        warning={title="WARNING",symbol="!",tint=color(255,185,94)},
        prompt={title="PROMPT",symbol="?",tint=color(193,170,255)}
    }
    local owner=tostring(R.config.id)
    if #owner>44 then owner=owner:sub(1,18).."..."..owner:sub(-23) end
    local anchor=R.config.manifest.noticeAnchor or "bottom-center"
    local atTop=anchor:sub(1,3)=="top"
    local atLeft,atRight=anchor:sub(-4)=="left",anchor:sub(-5)=="right"

    -- Split at a space when possible. Keep normal combining groups together.
    -- A single exceptionally long group must still fit a 79-byte label.
    local function wrap(message)
        local chunks={}
        for _,cell in ipairs(cells(message)) do
            if #cell<=79 then
                chunks[#chunks+1]=cell
            else
                for _,cp in utf8.codes(cell) do chunks[#chunks+1]=utf8.char(cp) end
            end
        end
        local result={}
        local i=1
        while i<=#chunks do
            local j,bytes,gap=i,0,nil
            while j<=#chunks and j-i<42 and bytes+#chunks[j]<=79 do
                bytes=bytes+#chunks[j]
                if chunks[j]==" " and j-i>=12 then gap=j end
                j=j+1
            end
            if j<=#chunks and gap and chunks[j]~=" " then j=gap end
            result[#result+1]=table.concat(chunks,"",i,j-1)
            i=j
            if chunks[i]==" " then i=i+1 end
        end
        return result
    end
    local function height(item)
        if not item then return 0 end
        if item.cachedText~=item.message then
            item.lines=wrap(item.message)
            item.cachedText=item.message
        end
        return 68+28*#item.lines
    end

    R.hook("beforeDraw",function(frame)
        if not R.noticeSnapshot or not R.grants["hud.notify"] or not R.grants["graphics.draw"] then return end
        local area=safe()
        if not area or area.width<360 or area.height<320 then return end
        local notice,prompt=R.noticeSnapshot(frame.time)
        if not notice and not prompt then return end
        reset()
        layer(127)
        local total=height(prompt)+height(notice)+(notice and prompt and 12 or 0)
        local scale=math.min(1,area.width/720,area.height/(total+48))
        -- Leave the opposite corner free where the area accommodates two
        -- columns or rows. Keep readable text on smaller viewports.
        if (atLeft or atRight) and area.width>=720 then scale=math.min(scale,area.width/1440) end
        if area.height>=total+48 then scale=math.min(scale,area.height/(2*(total+48))) end
        local left=area.x+(area.width-680*scale)/2
        if atLeft then left=area.x+20*scale end
        if atRight then left=area.x+area.width-700*scale end
        local bottom=area.y+area.height-24*scale
        if atTop then bottom=area.y+(24+total)*scale end
        local function card(item,theme)
            local h=height(item)
            local top=bottom-h*scale
            local function at(x,y) return {x=left+x*scale,y=top+y*scale} end
            local function rect(x,y,w,b,c,r)
                local p=at(x,y)
                p.width,p.height=w*scale,b*scale
                box(p,c,r*scale)
            end
            local function label(s,x,y,size,c,align)
                text(s,at(x,y),c,{size=size*scale,align=align or "left"})
            end
            rect(0,0,680,h,ink,18)
            circle(at(40,44),19*scale,theme.tint)
            if theme.symbol then
                label(theme.symbol,40,28,25,ink,"center")
            else
                line({at(31,44),at(38,51),at(50,37)},ink,4*scale)
            end
            label(theme.title,78,16,16,theme.tint)
            label(owner,654,16,16,muted,"right")
            for i,s in ipairs(item.lines) do label(s,78,42+(i-1)*28,22,white) end
            if item.durationMs then
                local width=602*math.min(1,(item.expiresAt-frame.time)/item.durationMs)
                rect(40,h-11,602,3,rail,1)
                if width>0 then rect(40,h-11,width,3,theme.tint,math.min(1,width/2)) end
            end
            bottom=top-12*scale
        end
        if prompt then card(prompt,themes.prompt) end
        if notice then card(notice,themes[notice.tone]) end
    end)
end
