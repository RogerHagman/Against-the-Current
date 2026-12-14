"""A hand-coloured chart study based on the game's traced Narrow Seas."""
from study import *
from math import sin, cos, pi
paper=render.surface((2140,1270),62,'vellum')
box=Rect(48,48,2044,1174)
ox,oy=box.topleft
w,h=box.size
sea=pygame.Surface((584,320))
pygame.surfarray.pixels3d(sea)[:]=v.chart.land().T[:,:,None]*255
land=pygame.surfarray.array3d(pygame.transform.smoothscale(sea,(w,h)))[:,:,0]>128
p=pygame.surfarray.array3d(paper).astype('float32')
g=p[ox:ox+w,oy:oy+h]
g[land]-=[14,11,11]
g[~land]-=[38,16,-7]
# Wash deeper near the coast, then add a second, fine offshore contour.
line=land.copy()
for i in range(20):
    around=line.copy()
    for ax in (0,1):
        for d in (-1,1):
            around |= np.roll(line,d,axis=ax)
    if i<3:g[around&~line]=[94,72,43]
    elif i in (9,17):g[around&~line]-=[48,38,10]
    else:g[around&~line]-=np.array([44,31,6])*(20-i)/20
    line=around
for i in range(1,4):
    x=535*i
    for j in range(-9,10):
        p[x+j]+=(-1 if j<0 else .6)*(10-abs(j))*1.6
paper=arr(p.transpose(1,0,2))
def pos(a,b):return round(ox+w*a/584),round(oy+h*b/320)

# Rhumb lines and ornament are clipped to the chart.
paper.set_clip(box)
rose=pos(382,69)
net=pygame.Surface(paper.get_size(),pygame.SRCALPHA)
for i in range(32):
    a=2*pi*i/32
    col=(126,49,26,83) if i%4==0 else (60,88,82,57)
    pygame.draw.line(net,col,rose,(rose[0]+3000*cos(a),rose[1]+3000*sin(a)),2)
for i in range(12):
    a=2*pi*i/12
    pygame.draw.line(net,(122,65,41,43),pos(82,254),(340+2600*cos(a),980+2600*sin(a)),1)
paper.blit(net,(0,0))
for i in range(210):
    x,y=rng.integers(30,w-30),rng.integers(25,h-30)
    if land[x,y] or math.dist((ox+x,oy+y),rose)<190:continue
    for u in (-8,0,8):
        pygame.draw.arc(paper,(143,145,116),(ox+x+u,oy+y,9,6),pi,2*pi)
for rad,c,t in [(141,ink,3),(135,ink,1),(122,ink,2),(118,bronze,1),(80,bronze,2)]:
    pygame.draw.circle(paper,c,rose,rad,t)
for i in range(64):
    a=pygame.Vector2(0,1).rotate(i*360/64)
    pygame.draw.line(paper,wine if i%4==0 else bronze,a*124+rose,a*134+rose,3 if i%4==0 else 1)
star(paper,rose,151,16)
for k,label in enumerate('NESW'):
    ui.text(paper,f['bold'],label,pygame.Vector2(0,-172).rotate(k*90)+rose,wine,'center')
def write(txt,font,point,c=ink):
    for u in (-2,0,2):
        for z in (-2,0,2):
            ui.text(paper,f[font],txt,(point[0]+u,point[1]+z),(234,211,167),'center')
    ui.text(paper,f[font],txt,point,c,'center')
for t,a,b in [('England',168,119),('France',316,269),('Flanders',389,207),('Wales',97,123)]:
    write(t,'title',pos(a,b),bronze)
for t,a,b in [('Mare Germanicum',276,59),('The Channel',141,232),('Irish Sea',64,71)]:
    ui.text(paper,f['narration'],t,pos(a,b),(84,102,92),'center')
offsets={'Dublin':(68,10),'Bremen':(-8,-28),'Calais':(26,38),'Brugge':(42,35),
         'Bristol':(-8,-36),'London':(-28,-34),'Newcastle':(-90,12),'Harfleur':(32,40)}
for port in v.chart.ports:
    pt=pos(*port.position)
    dx,dy=offsets.get(port.name,(0,-31))
    write(port.name,'bold' if port.name=='London' else 'body',(pt[0]+dx,pt[1]+dy))
    dots(paper,ink,pt,10)
    dots(paper,lit,pt,7)
    dots(paper,wine,pt,5)
# Cartouche
rect=Rect(86,976,615,207)
pygame.draw.rect(paper,(230,202,151),rect)
for k,c in [(0,ink),(7,bronze),(16,bronze)]:
    pygame.draw.rect(paper,c,rect.inflate(-k,-k),2)
for a in (110,675):
    for b in (1000,1159):star(paper,(a,b),19)
ui.text(paper,f['heading'],"A pilot’s chart of", (394,1026),wine,'center')
ui.text(paper,f['market_title'],"The Narrow Seas",(394,1092),ink,'center')
ui.text(paper,f['italic'],"From the Channel to the German Sea",(394,1147),ink,'center')
paper.set_clip(None)
for k in (0,5,20,25):
    pygame.draw.rect(paper,bronze if k!=5 else ink,box.inflate(k*2,k*2),2)
for i in range(56):
    for y in (box.top-18,box.bottom+7):
        if i%2==0:pygame.draw.rect(paper,bronze,(ox+round(i*w/56),y,round(w/56),11))
for i in range(32):
    for x in (box.left-18,box.right+7):
        if i%2==0:pygame.draw.rect(paper,bronze,(x,oy+round(i*h/32),11,round(h/32)))
s=deskart.copy()
s.fill((29,16,11),(61,85,2140,1270))
s.blit(paper,(50,65))
render.export(s,'chart')
