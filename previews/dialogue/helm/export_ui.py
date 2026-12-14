"""Generate text-free game surfaces from the accepted brass and linen study."""
import ivory as art
from ivory import pg, Rect, root, helm, subprocess

dest = root.parents[2]/'assets/desk'
dest.mkdir(exist_ok=True)
pg.display.init()
pg.display.set_mode((1,1))
art.out = pg.Surface((2560,1440))
canvas = art.out


def save(name, rect):
    block = canvas.subsurface(rect)
    subprocess.run(['convert','-size','%dx%d'%block.get_size(),'-depth','8','rgb:-','-quality','96',
                    str(dest/(name+'.webp'))],input=pg.image.tobytes(block,'RGB'),check=True)


art.rail(0)
canvas.blit(art.golden_paper(),(12,10))
art.frame(Rect(8,6,2544,78),[art.black,art.bronze,art.gold,art.bronze,art.black])
art.compass(57,45,43)
for x in (565,1000,1520,1992,2340):
    art.divider(x,45)
art.pin(2530,44)
save('header',(0,0,2560,90))
art.rail(1350)
save('footer',(0,1350,2560,90))
for key in ('purse','bank','debt'):
    pg.image.save(pg.transform.smoothscale(art.emblem(key),(34,34)),dest/(key+'.png'))
pg.image.save(art.shot_icon(),dest/'shot.png')

r=Rect(72,132,1890,1176)
area=r.inflate(84,84)
canvas.blit(art.paper(*area.size),area)
art.frame(area)
art.frame(r.inflate(6,6),[art.bronze,art.black,art.ink])
for x in range(0,r.width,12):
    for y in (r.y-32,r.bottom+28):
        canvas.fill(art.bronze,(r.x+x,y,1,7 if x%60==0 else 4))
for y in range(0,r.height,12):
    for x in (r.x-32,r.right+28):
        canvas.fill(art.bronze,(x,r.y+y,7 if y%60==0 else 4,1))
art.corners(area)
canvas.fill(art.ink,r)
save('chart',area)

for key,w,split in [('harbour',864,430),('helm',1024,390)]:
    board=Rect(0,0,w,138)
    canvas.blit(art.oak(*board.size),board)
    art.frame(board)
    card=board.inflate(-30,-30)
    canvas.blit(art.paper(*card.size),card)
    art.etching(card,57,60,134)
    art.frame(card,[art.black,art.gold,art.bronze])
    art.compass(75,69,51)
    art.divider(split,69)
    art.corners(board)
    save(key,board)

board=Rect(15,90,2004,1260)
card=Rect(40,199,1954,1126)
canvas.blit(art.oak(*board.size),board)
art.frame(board)
art.corners(board)
canvas.blit(art.paper(*card.size),card)
art.etching(card,1760,884,252)
art.frame(card)
scene=Rect(74,234,552,750)
canvas.fill(art.black,scene)
art.frame(scene)
save('town',board)
save('tab',(690,250,310,84))
outer=Rect(0,0,552,200)
canvas.blit(art.oak(*outer.size),outer)
art.frame(outer,[art.black,art.bronze,art.light,art.bronze,art.black])
art.frame(outer.inflate(-22,-22),art.metal[:5])
save('portrait',outer)
art.out=pg.Surface((70,70),pg.SRCALPHA)
art.corner(0,0,1,1)
pg.image.save(art.out,dest/'corner.png')
