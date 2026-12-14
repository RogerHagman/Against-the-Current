"""Six open binding studies, using the game's own volumes, figures and fonts."""
import sys
import math
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent / "bindings"))
import study as st
from study import pygame, ui, render, ledger, f, Rect, v, book, np
render.root = root
gold = (176,124,44)
black = (50,34,19)
red = (139,45,24)
navy = (36,66,100)
green = (32,77,64)

def write(s, face, label, x, y, colour=black, align='topleft'):
    return ui.text(s,f[face],label,(x,y),colour,align)

def paragraph(s,font,words,x,y,w,c):
    for line in ui.wrap(f[font],words,w):
        write(s,font,line,x,y,c)
        y += f[font].get_linesize()+4
    return y

def ornament(s,x,y,r,tint):
    # Gilt quatrefoil with a stone centre.
    for i in range(4):
        a,b = pygame.Vector2(0,-r*.52).rotate(i*90)
        for radius,colour in ((.53,gold),(.37,tint),(.18,st.lit)):
            st.dots(s,colour,(round(x+a),round(y+b)),round(radius*r))
    st.dots(s,gold,(x,y),r//2)
    st.dots(s,st.lit,(x-1,y-1),r//4)

def illuminate(s,tint):
    for side in (0,1):
        for inset,colour in [(23,gold),(28,tint),(32,gold)]:
            pygame.draw.rect(s,colour,(1000*side+inset,inset,1000-2*inset,1110-2*inset),2)
        for x in (1000*side+29,1000*side+971):
            for y in (28,1081):
                ornament(s,x,y,20,tint)
        for y in (28,1081):
            for x in range(1000*side+100,1000*side+901,100):
                ornament(s,x,y,9,tint)
        x=41 if not side else 1959
        for y in range(105,1020,72):
            pygame.draw.arc(s,gold,(x-12,y,24,72),-math.pi/2,math.pi/2,2)
            ornament(s,x,y,9,tint)

def ship(s,x,y,tint):
    # A little marginal drawing of a square-sailed cog.
    def line(points,c=black,width=3):
        pygame.draw.lines(s,c,False,[(x+i,y+j) for i,j in points],width)
    for i in range(5):
        line([(-147+i*9,8*i),(-120+i*7,42+i*4),(-88,61+i*4),(79,61+i*4),(121-i*5,38+i*5),(147-i*6,-9+i*7)],tint,2)
    line([(-155,-15),(-120,3),(-78,14),(70,14),(158,-24)],tint,4)
    line([(-140,24),(-140,-38),(-86,-38),(-86,12)])
    line([(85,9),(85,-44),(136,-44),(136,15)])
    line([(0,40),(0,-174)],tint,5)
    line([(0,-174),(81,-160),(0,-148)],red,5)
    line([(-107,-125),(104,-125)],tint,5)
    line([(-147,-12),(-91,-126),(0,-168),(87,-126),(145,-18)],black,2)
    for u in (-87,-60,-30,0,30,60,87):
        line([(u,-123),(u+8,-93),(u+8,-70),(u,-44+int(abs(u)/6))],tint,2)
    line([(-87,-30),(-39,-42),(0,-44),(49,-40),(87,-30)],tint)
    for i in range(3):
        line([(u,80+i*13+4*math.sin(.12*u+i)) for u in range(-189+i*20,190-i*20,3)],navy,2)

def spread(volume,fine,tint,blank=False):
    s=pygame.Surface((2000,1110))
    for side in (0,1):
        page=render.surface((1000,1110),44+side,'linen' if fine else 'vellum')
        s.blit(pygame.transform.flip(page,side,False),(1000*side,0))
    if fine and volume=='ledger':
        for x in (16,1016):
            pygame.draw.rect(s,gold,(x,15,968,1080),2,8)
    elif fine and volume!='marine':
        illuminate(s,tint)
    elif fine:
        for x in (16,1016):
            pygame.draw.rect(s,navy,(x,15,968,1080),2)
            pygame.draw.rect(s,gold,(x+6,21,956,1068),1)
    else:
        # Thumb marks and salt-darkened margins, keeping the writing block clear.
        a=pygame.surfarray.pixels3d(s)
        x,y=np.ogrid[:2000,:1110]
        wear=np.exp(-np.minimum(np.minimum(x,1999-x),np.minimum(y,1109-y))/32)
        a[:]=np.clip(a-(wear*(30+st.rng.normal(0,8,(2000,1110))))[:,:,None],0,255)
        del a
    if blank:
        return s
    if volume in ('ledger','marine','saddle'):
        v.bought_bindings.add('ledger-fine')
        v.bindings['ledger']='ledger-fine' if volume=='ledger' and fine else 'ledger-work'
        book.draw_entries(s,Rect(0,0,1000,1110),Rect(1000,0,1000,1110),v,(-1,-1))
        return s
    data=ledger.RUTTER if volume=='rutter' else ledger.METEOROLOGICA
    for side,leaf in enumerate(data['pages'][:2]):
        x=side*1000+83
        heading=data['title'] if side==0 else data['glossator']
        write(s,'heading' if not side else 'italic',heading,x,69,tint)
        pygame.draw.line(s,gold if fine else st.bronze,(x,119),(x+836,119),2)
        write(s,'market_title',leaf['heading'],x,143,red if fine else tint)
        y=paragraph(s,'narration',leaf['text'],x,234,834,black)
        y+=25
        pygame.draw.line(s,gold if fine else st.bronze,(x,y),(x+205,y),3)
        if fine:ornament(s,x+221,y,11,tint)
        y=paragraph(s,'body',leaf['gloss'],x,y+27,834,tint)
        if 'figure' in leaf:
            book.draw_figure(s,leaf['figure'],Rect(x,y+24,832,983-y))
        else:
            assert y<730, y
            ship(s,x+413,855,tint)
        write(s,'body',str(side+1),x+418,1034,tint,'center')
    return s

def hardware(s,volume,fine,tint):
    if (fine and volume=='ledger') or volume in ('saddle','marine'):
        return
    for side in (-1,1):
        edge=1120+side*1040
        if fine:
            for y in range(200,1210,63):
                ornament(s,edge,y,12,tint)
            for x in range(190,2070,75):
                ornament(s,x,124,8,tint)
        elif volume=='rutter':
            for y in [325,1012]:
                for j in range(4):
                    pts=[(edge+side*i,y+int(9*math.sin(i/15)+3*j)) for i in range(-12,73)]
                    pygame.draw.lines(s,[(65,32,14),st.brass,(123,77,42),st.lit][j],False,pts,3)
        elif volume=='ledger':
            pygame.draw.rect(s,(53,27,17),(edge-31,814,62,81))
            pygame.draw.rect(s,st.brass,(edge-30,817,60,76),6,9)
            pygame.draw.line(s,st.lit,(edge-30,855),(edge+5,855),6)
        else:
            for y in range(182,1230,23):
                pygame.draw.line(s,(211,168,112),(edge-6,y),(edge+6,y+9),3)
    if fine:
        for y in (228,471,702,925,1150):
            ornament(s,1120,y,14,tint)

def game_asset(name,key,colour,tint,fine):
    # Keep the thick outer boards outside the live type area.
    art=st.binding(key,colour,tint,spread=spread(name,fine,tint,True),volume='game',fine=fine)
    hardware(art,name,fine,tint)
    paper=pygame.Surface((2040,1220))
    def slices(a,b):
        return zip(a,a[1:],b,b[1:])
    for x,x2,u,u2 in slices([41,120,2120,2199],[0,40,2000,2040]):
        for y,y2,w,w2 in slices([89,145,1260,1317],[0,34,1186,1220]):
            block=art.subsurface((x,y,x2-x,y2-y))
            paper.blit(pygame.transform.smoothscale(block,(u2-u,w2-w)),(u,w))
    render.root=root.parents[2]/'assets/books/spreads'
    render.export(paper,key)
    render.root=root

for key,colour,tint,fine in [('saddle',(143,77,34),(92,44,18),False),
                             ('marine',(19,53,64),(31,86,88),True)]:
    game_asset(key,key,colour,tint,fine)
    render.export(st.binding(key,colour,tint,spread=spread(key,fine,tint),volume='ledger',fine=fine),key)
for name,plain,rich,tint in [('rutter',(137,76,37),(24,63,45),green),
                             ('weather',(55,66,77),(24,44,106),navy),
                             ('ledger',(92,46,26),(101,21,24),red)]:
    for fine in (False,True):
        colour=rich if fine else plain
        key=name+('-fine' if fine else '-work')
        art=st.binding(key,colour,tint,spread=spread(name,fine,tint),volume=name,fine=fine)
        hardware(art,name,fine,tint)
        render.export(art,key)
        game_asset(name,key,colour,tint,fine)
