"""Brass and ivory study, with live charts, port dialogue and unchanged instruments."""
import render_helm as helm
import close
import json

weather_tips = {}
from money import emblem
from render_helm import pygame as pg, Rect, Vector2, ui, main, seas, root, almanac, subprocess
from render import surface
import numpy as np
from functools import lru_cache

ink=(60,34,19)
soft=(104,68,41)
wine=(130,41,23)
gold=(230,179,93)
light=(255,226,160)
bronze=(130,79,31)
black=(32,15,8)
cream=(255,242,207)
metal=[black,bronze,gold,light,gold,(199,138,63),(161,98,36),bronze,black]

@lru_cache(None)
def oak(w,h):
    rng=np.random.default_rng(42)
    y,x=np.indices((h,w),dtype='f')
    stripe=y+4*np.sin(x/210+y/35)+2*np.sin(x/69+y/34)
    for a,b in [(322,48),(1797,81),(1070,15)]:
        stripe+=9*np.exp(-((x-a)/95)**2-((y-b)/29)**2)
    shade=8*np.sin(stripe*.8)+5*np.sin(stripe*2)+7*np.cos(stripe*.21)+rng.normal(0,4,x.shape)
    shade+=rng.normal(0,5,h+80)[(stripe+15).astype(int)]
    shade+=10*np.cos(x/128)-22*np.exp(-np.minimum(y,h-y)/9)
    rgb=np.clip([80,39,19]+shade[...,None]*[1,.64,.34],0,255).astype('uint8')
    return pg.image.frombytes(rgb.tobytes(),(w,h),'RGB')

@lru_cache(None)
def paper(w,h):
    linen=surface((w+55,h),25,'linen')
    return linen.subsurface((55,0,w,h))

def text(font,label,x,y,col=ink,anchor='midleft'):
    return ui.text(out,helm.fonts[font],str(label),(x,y),col,anchor)

def frame(r,tones=metal):
    for i,c in enumerate(tones):
        pg.draw.rect(out,c,r.inflate(-2*i,-2*i),1)

def rail(y):
    out.blit(oak(2560,90),(0,y))
    for k in (3,82):
        for i,c in enumerate([black,bronze,light,bronze,black]):
            out.fill(c,(0,y+k+i,2560,1))

def pin(x,y,r=8):
    for i,c in enumerate([black,bronze,light,gold,bronze]):
        pg.draw.circle(out,c,(x,y),max(1,r-i))
    pg.draw.line(out,ink,(x-r//2,y+r//3),(x+r//2,y-r//3),2)

def star(x,y,r):
    for n in range(8):
        d=Vector2(0,-1).rotate(45*n)
        for side,c in [(-1,light),(1,bronze)]:
            pg.draw.polygon(out,c,[(x,y),Vector2(x,y)+d*r,Vector2(x,y)+d.rotate(90*side)*r*.21])
    pin(x,y,5)

def corner(x,y,s,t):
    for i,c in enumerate([black,light,bronze,gold,bronze]):
        pts=[(x+s*(u+i),y+t*(v+i)) for u,v in [(0,0),(68-i*3,0),(59-i*3,10),(38-i*2,10),
              (32-i*2,18),(18,32-i*2),(10,38-i*2),(10,59-i*3),(0,68-i*3)]]
        pg.draw.polygon(out,c,pts)
    pin(x+14*s,y+14*t,8)

def corners(r):
    for x,s in [(r.left,1),(r.right-1,-1)]:
        for y,t in [(r.top,1),(r.bottom-1,-1)]:
            corner(x,y,s,t)

def compass(x,y,r):
    for i,c in enumerate(metal+[cream]):
        pg.draw.circle(out,c,(x,y),r-i)
    for n in range(48):
        u=Vector2(0,-1).rotate(n*7.5)
        pg.draw.line(out,soft,Vector2(x,y)+u*(r-10),Vector2(x,y)+u*(r-(16 if n%3==0 else 13)))
    img=pg.image.load(root.parents[2]/'assets/chart_table/instruments/wind-rose.png')
    rose=pg.transform.smoothscale(img,(int((r-8)*1.43),2*(r-8)))
    out.blit(rose,rose.get_rect(center=(x,y)))

def divider(x,y):
    for i,c in enumerate([black,bronze,light,bronze,black]):
        out.fill(c,(x+i,y-22,1,44))
    star(x+2,y,9)

@lru_cache(None)
def shot_icon():
    """A single dark iron sphere reflecting cool sky and warm light from the rail."""
    y,x=np.indices((34,36),dtype=float)
    u,v=(x-16.5)/14.7,(y-15)/14.7
    r=np.hypot(u,v)
    z=np.sqrt(np.clip(1-r*r,0,1))
    rng=np.random.default_rng(16)
    grain=rng.normal(0,1,r.shape)
    light=np.clip(-.53*u-.73*v+.42*z,0,1)
    # A broken glint across the upper arc, with a much dimmer reflection below.
    glint=np.exp(-((u+.42)/.26)**2-((v+.54+.65*(u+.42))/.13)**2)
    rim=np.exp(-((r-.91)/.065)**2)
    bounce=np.clip(.76*u+.65*v,0,1)*np.exp(-((r-.84)/.12)**2)
    tone=light**1.45*(1+.12*grain)
    rgb=([23,21,23]+tone[:,:,None]*[88,99,106]
         +(glint*(1+.18*grain))[:,:,None]*[115,112,99]
         +(rim*(.25+light))[:,:,None]*[88,89,82]
         +bounce[:,:,None]*[123,83,44]+grain[:,:,None]*4)
    rgb[r>.96]=[25,16,12]
    shadow=np.exp(-((x-19)/12)**2-((y-29.7)/2.3)**2)
    rgba=np.zeros((34,36,4),dtype=np.uint8)
    rgba[:,:,:3]=np.clip(rgb,0,255)
    rgba[:,:,3]=np.maximum(np.clip((1.03-r)*15,0,1)*255,shadow*205)
    art=pg.image.frombytes(rgba.tobytes(),(36,34),'RGBA')
    return art

@lru_cache(None)
def golden_paper():
    # Turn a strip of the sidebar's original unprinted parchment across the rail.
    backing=pg.image.load(root.parents[2]/'assets/sidebar/panel-backing.jpg')
    strip=pg.transform.rotate(backing.subsurface((260,50,78,2420)),90)
    return pg.transform.smoothscale(strip,(2536,70))

def header(v,finish):
    walnut=finish=='walnut'
    parchment=finish=='parchment'

    rail(0)
    plate=Rect(566,12,1422,66)
    if parchment:
        out.blit(golden_paper(),(12,10))
        frame(Rect(8,6,2544,78),[black,bronze,gold,bronze,black])
        divider(565,45)
        divider(1992,45)
    else:
        text('title','Against the Current',112,46,black)
    compass(57,45,43)
    text('title','Against the Current',110,43,wine if parchment else light)
    if walnut:
        # Keep the grain visible beneath the shaded recess.
        out.fill((159,172,184),plate,special_flags=pg.BLEND_RGB_MULT)
        frame(plate,[black,bronze,gold,bronze,black])
    elif not parchment:
        out.blit(paper(*plate.size),plate)
        frame(plate,metal[0:5])
    if not parchment:
        for x in (581,1972):pin(x,45,7)
    x=605
    if v.docked:
        flag=helm.d.flags[v.sea.port(v.docked.name).nation]
        flag_rect=flag.get_rect(midleft=(x,45))
        if walnut or parchment:
            frame(flag_rect.inflate(6,6),[black,gold,black])
        out.blit(flag,flag_rect)
        x+=flag.get_width()+14
        x=text('bold',v.docked.name,x,44,cream if walnut else wine).right+20
    place=text('italic' if v.docked else 'speech',v.sea.name,x,44,
               (light if v.docked else cream) if walnut else wine)
    assert place.right < 990, place
    for x in [1000,1520]:
        if walnut or parchment:
            divider(x,45)
            continue
        out.fill((183,141,81),(x,24,2,42))
        pg.draw.polygon(out,bronze,[(x,38),(x+6,45),(x,52),(x-6,45)])
    sky=v.sky()
    icon=helm.d.icons[sky.icon]
    out.blit(icon,icon.get_rect(midleft=(1022,45)))
    label=text('italic',sky.name.replace('Fair, some cloud','Fair')+',',1032+icon.get_width(),44,light if walnut else soft)
    heat,cold=v.exposure()
    colour=ui.HOT if heat else ui.COLD if cold else cream
    temp=text('bold',f'{v.temperature()}°C',label.right+8,45,colour if walnut else ink)
    # The current voyage has no ammunition inventory. Show a sample count in this study.
    stores=[(helm.d.icons['lumber'],v.lumber),(shot_icon(),12),
            (helm.d.icons['food'],v.hold.owned(ui.SUPPLIES[0])),
            (helm.d.icons['water'],v.hold.owned(ui.SUPPLIES[1]))]
    widths=[icon.get_width()+8+helm.fonts['bold'].size(str(value))[0] for icon,value in stores]
    gap=min(22,(1520-temp.right-sum(widths))//5)
    assert gap>=8, gap
    x=temp.right+gap
    for icon,value in stores:
        out.blit(icon,icon.get_rect(midleft=(x,45)))
        x=text('bold',value,x+icon.get_width()+8,45,cream if walnut else ink).right+gap
    assert x<=1520, x
    if walnut or parchment:
        amounts=(v.hold.coins,round(v.account.deposit),round(v.account.debt))
        for x,kind,amount in zip((1540,1700,1840),('purse','bank','debt'),amounts):
            icon=pg.transform.smoothscale(emblem(kind),(34,34))
            out.blit(icon,icon.get_rect(midleft=(x,45)))
            tone=ink if parchment else cream
            if kind=='debt' and amount:
                tone=wine if parchment else ui.DEBT
            text('bold',f'{amount:,}',x+43,45,tone)
    else:
        x=1534
        for label,num in [('Purse',v.hold.coins),('Bank',round(v.account.deposit)),('Debt',round(v.account.debt))]:
            x=text('heading',label,x,45,wine).right+8
            x=text('bold',f'{num:,}',x,45).right+17
    day,hour=ui.clock(v.hours)
    text('body',f"{day[:3]} {almanac.date(int(v.hours//24))}   ·   {hour}",2030,44,ink if parchment else cream)
    divider(2340,45)
    text('heading','Docked' if v.docked else 'At sea',2435,44,wine if parchment else light,'center')
    pin(2530,44)

def keys(items,x,y,space,onpaper=False):
    for key,label in items:
        w=max(45,helm.fonts['bold'].size(key)[0]+28)
        rect=Rect(x,y-23,w,46)
        pg.draw.rect(out,black,rect.move(1,3),border_radius=5)
        for i in range(46):
            t=i/46
            col=tuple(int(a+(b-a)*t) for a,b in zip(light,(185,121,49)))
            out.fill(col,(x,rect.y+i,w,1))
        frame(rect,[black,bronze,light,bronze])
        text('bold',key,*rect.center,ink,'center')
        x=text('body',label,rect.right+12,y,ink if onpaper else cream).right+space
    return x

def footer(v,room):
    rail(1350)
    if room: commands=[('Enter','Listen on'),('2','Previous'),('L','Read in ledger'),('Esc','Leave table')]
    elif v.docked: commands=[('Z','Chart'),('R','Repair'),('V','Sound'),('Esc','Leave')]
    else: commands=[('Up / Down','Reef'),('Left / Right','Steer'),('Space','Anchor'),('Z','Zoom')]
    keys(commands,40,1396,36)
    divider(1100,1395)
    keys([('M','Map'),('I','Cabin'),('H','Hold'),('P','Rations')]+([] if room else [('L','Ledger')]),1164,1396,30)
    divider(2080,1395)
    keys([('F5','Save'),('F11','Full screen')],2140,1396,26)

def etching(r,x,y,radius):
    # A navigator's rose, ruled in fading iron-gall ink.
    layer=pg.Surface(r.size,pg.SRCALPHA)
    center=Vector2(x,y)
    colour=(144,91,36,49)
    for i in range(32):
        u=Vector2(0,-1).rotate(i*11.25)
        end=center+u*radius
        pg.draw.aaline(layer,colour,center,center+u*3000)
        if i%4==0:
            for n in (-6,6):
                pg.draw.aaline(layer,colour,end,center+u.rotate(n*11.25)*radius)
        if i%2==0:
            for side,a in [(-1,32),(1,12)]:
                pg.draw.polygon(layer,(147,89,29,a),[center,center+u*radius*(.86 if i%4==0 else .55),
                                                        center+u.rotate(90*side)*radius*.11])
    for n in (1,.98,.90,.48,.36):
        pg.draw.circle(layer,colour,center,int(radius*n),2)
    for k in range(120):
        u=Vector2(0,-1).rotate(3*k)
        pg.draw.line(layer,colour,center+u*radius*.98,center+u*radius*(.90 if k%5==0 else .95),2)
    out.blit(layer,r)

def view(v,coast):
    r=helm.d.chart_rect
    area=r.inflate(84,84)
    chart=out.subsurface(r).copy()
    out.blit(paper(*area.size),area)
    frame(area)
    frame(r.inflate(6,6),[bronze,black,ink])
    for i in range(0,r.width,12):
        for y in (r.y-32,r.bottom+28):
            out.fill(bronze,(r.x+i,y,1,7 if i%60==0 else 4))
    for i in range(0,r.height,12):
        for x in (r.x-32,r.right+28):
            out.fill(bronze,(x,r.y+i,7 if i%60==0 else 4,1))
    ui.DegreeScale(r,helm.fonts).draw(out,helm.bounds)
    out.blit(chart,r)
    corners(area)
    if v.docked:
        title='Port of '+v.docked.name
        sub='Kingdom of England'
        group=[('T','Go ashore'),('E','Cast off')]
    else:
        title='At the helm'
        sub='Cog   ·   Full sail'
        group=[('C','Read water'),('W','Bowlines'),('R','Repair')]
    y=164 if coast else 1136
    board=Rect(110,y,1024 if not v.docked else 864,138)
    shadow=pg.Surface(board.size,pg.SRCALPHA)
    shadow.fill((28,16,6,104))
    out.blit(shadow,board.move(7,9))
    out.blit(oak(*board.size),board)
    frame(board)
    card=board.inflate(-30,-30)
    out.blit(paper(*card.size),card)
    etching(card,57,60,134)
    frame(card,[black,gold,bronze])
    compass(185,y+69,51)
    text('speech',title,255,y+50,wine)
    text('italic',sub,255,y+90,soft)
    split=540 if v.docked else 500
    divider(split,y+69)
    keys(group,split+30,y+69,20,True)
    corners(board)

def rule(x,y,w):
    out.fill((187,149,93),(x,y,w,2))

def backroom(v):
    inn=helm.inn
    board=Rect(15,90,2004,1260)
    out.blit(oak(*board.size),board)
    frame(board)
    corners(board)
    card=Rect(40,199,1954,1126)
    out.blit(paper(*card.size),card)
    etching(card,1760,884,252)
    frame(card)
    x=62
    for k,label in inn.tabs:
        w=helm.fonts['body'].size(label)[0]+59
        if k=='inn':
            tab=Rect(x,119,w,84)
            out.blit(paper(*tab.size),tab)
            frame(tab,metal[:5])
        text('body',label,x+w//2,159,wine if k=='inn' else cream,'center')
        x+=w
    text('body','Leave',1946,157,light,'midright')
    art=inn.back_room(inn.painting_name(v,v.docked.name))
    out.blit(pg.transform.smoothscale(art,(534,732)),(83,243))
    frame(Rect(74,234,552,750))
    corners(Rect(74,234,552,750))
    x=687
    text('heading','London   ·   The inn',x,256,wine)
    text('market_title','The back room',x-3,318)
    text('italic','Common room',1930,311,soft,'midright')
    rule(x,367,1250)
    for i,row in enumerate(inn.rows(v,())[:4]):
        y=415+77*i
        if not i:
            out.fill((233,211,167),(x-12,y-36,1272,72))
            out.fill(wine,(x-12,y-36,7,72))
        icon=helm.d.large_icons.get(row.icon) or helm.d.icons[row.icon]
        out.blit(icon,icon.get_rect(midleft=(x+10,y)))
        text('bold',row.name,x+84,y)
        text('italic',row.cells[0][1],x+323,y,soft)
        text('body',row.buttons[0].label+' coins',x+910,y,wine,'midright')
        text('body',row.yours or 'Wait',x+1220,y,soft,'midright')
        rule(x,y+38,1250)
    y=1022
    for j,line in enumerate(inn.greeting(v,())[:2]):
        font='body' if j==0 else 'italic'
        for part in ui.wrap(helm.fonts[font],line,540):
            text(font,part,80,y,ink if not j else soft)
            y+=32
        y+=15
    page=inn.conversation.current
    text('heading','An old seadog’s tale',x,767,wine)
    text('body',f'Passage {inn.conversation.index+1} of {len(inn.conversation.pages)}',1935,767,soft,'midright')
    text('market_title',page.title,x-3,836)
    text('narration',page.direction,x,921,wine)
    y=998
    font='speech' if len(ui.wrap(helm.fonts['speech'],'“'+page.words+'”',1225))<=4 else 'body'
    for line in ui.wrap(helm.fonts[font],'“'+page.words+'”',1225):
        text(font,line,x,y)
        y+=50 if font=='speech' else 36
    rule(x,1188,1250)
    star(x+625,1189,16)
    final=inn.conversation.index+1==len(inn.conversation.pages)
    keys([('1','Thank him' if final else 'Listen on')],x,1254,0,True)
    if inn.conversation.index:
        keys([('2','Previous')],920,1254,0,True)
    keys([('L','Read in ledger')],1145,1254,0,True)

def defer_labels(view,scene,voyage,fonts,**kwargs):
    # Draw both sets of labels on the same captured frame so ships and waves stay still.
    global label_view
    label_view=view


def show(canvas,v,name):
    if name not in ('coast','harbour'):
        render_frame(canvas,v,name)
        return
    for visible in (True,False):
        frame=canvas.copy()
        draw_labels(label_view,frame.subsurface(helm.d.chart_rect),v,helm.fonts,building_labels=visible)
        suffix='' if visible else '-bare'
        original_show(frame,v,name+suffix)
        render_frame(frame,v,name,suffix)


def render_frame(canvas,v,name,suffix=''):
    global out
    weather_tips[name]=f"{v.sky().name}, {v.temperature()}°C. {ui.weather_words(v)}"
    out=canvas.copy()
    if name=='story':
        backroom(v)
    else:
        view(v,name=='coast')
    footer(v,name=='story')
    def sidebar(img):
        return pg.image.tobytes(img.subsurface(helm.d.sidebar_rect),'RGB')
    for finish in ('ivory','walnut','parchment'):
        header(v,finish)
        assert sidebar(out)==sidebar(canvas)
        subprocess.run(['convert','-size','2560x1440','-depth','8','rgb:-','-quality','94',
                        str(root/f'{name}{suffix}-{finish}.webp')],input=pg.image.tobytes(out,'RGB'),check=True)
        if name=='harbour' and finish=='parchment':
            pg.image.save(out.subsurface((0,0,2560,90)),root/'parchment-detail.png')
        if name=='harbour' and finish=='walnut':
            pg.image.save(out.subsurface((554,0,1450,90)),root/'walnut-detail.png')

if __name__=='__main__':
    # Finish the terrain before capturing a still.
    close.PAINT_BUDGET=1.0
    original_show=helm.show
    draw_labels=close.CloseView.draw_labels
    close.CloseView.draw_labels=defer_labels
    helm.show=show
    main.main(seas.NARROW_SEAS,helm.Shots())
    (root/'weather.js').write_text('const weatherTips = '+json.dumps(weather_tips,indent=2,ensure_ascii=False)+';\n')
