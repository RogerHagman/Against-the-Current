"""Static studies only. Run with the project Python from the checkout."""
from pathlib import Path
import sys
import os
import math
import subprocess
os.environ['SDL_VIDEODRIVER']='dummy'
os.environ['SDL_AUDIODRIVER']='dummy'
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parents[2]))
sys.path.insert(0,str(root.parent/'finishes'))
import pygame
from pygame import Vector2, Rect
import main,seas,ui,almanac,port_ui
from render import surface
from vessels import COG
from sailing import LORE

cream=(249,237,204)
gold=(232,191,113)
muted=(187,198,186)
rim=(157,123,71)
deep=(13,30,37)
blue=(25,53,62)
dark=(10,21,26)
original=ui.Desk.draw
draw_port=port_ui.PortScreen.draw

def capture(desk,canvas,v,*args,**kw):
 global d,fonts,bounds
 d=desk
 bounds=args[3]
 fonts=d.fonts
 original(d,canvas,v,*args,**kw)

def port(screen,*args):
 global inn
 inn=screen
 draw_port(screen,*args)

ui.Desk.draw=capture
port_ui.PortScreen.draw=port

def word(font,label,x,y,col=cream,anchor='midleft'):
 return ui.text(out,fonts[font],label,(x,y),col,anchor)

def rule(x,y,w,h=2,col=rim):
 out.fill(col,(x,y,w,h))

def crest(x,y,r):
 pygame.draw.circle(out,rim,(x,y),int(r*.76),2)
 for i in range(8):
  vec=Vector2(0,-1).rotate(i*45)
  end=Vector2(x,y)+vec*r*(1 if i%2==0 else .7)
  for sign,c in [(1,gold),(-1,rim)]:
   pygame.draw.polygon(out,c,[(x,y),end,Vector2(x,y)+vec.rotate(90*sign)*r*.18])
 pygame.draw.circle(out,cream,(x,y),3)

def header(v):
 rule(0,0,2560,89,deep)
 rule(26,79,2508,2)
 crest(62,41,34)
 word('title','Against the Current',118,38,gold)
 rule(584,18,2,47)
 x=622
 if v.docked:
  flag=d.flags[v.sea.port(v.docked.name).nation]
  out.blit(flag,flag.get_rect(midleft=(x,41)))
  x+=flag.get_width()+16
 word('speech',v.docked.name if v.docked else v.sea.name,x,40)
 rule(968,18,2,47)
 x=998
 for name,value in [(v.sky().icon,f'{v.temperature()}°C'),('lumber',v.lumber),('food',v.hold.owned(ui.SUPPLIES[0])),('water',v.hold.owned(ui.SUPPLIES[1]))]:
  icon=d.icons[name]
  out.blit(icon,icon.get_rect(midleft=(x,41)))
  x=word('bold',str(value),x+icon.get_width()+10,40).right+30
 rule(1420,18,2,47)
 x=1450
 for label,num in [('Purse',v.hold.coins),('Bank',round(v.account.deposit)),('Debt',0)]:
  x=word('heading',label,x,40,gold).right+15
  x=word('bold',f'{num:,}',x,41).right+32
 rule(2016,18,2,47)
 day,hour=ui.clock(v.hours)
 word('body',f"{day[:3]} {almanac.date(int(v.hours//24))}   ·   {hour}",2050,41)
 word('heading','Docked' if v.docked else 'At sea',2510,40,gold,'midright')

def keys(items,x,y,space):
 for k,label in items:
  w=max(43,fonts['bold'].size(k)[0]+22)
  r=Rect(x,y-21,w,43)
  pygame.draw.rect(out,(32,62,70),r,border_radius=4)
  pygame.draw.rect(out,rim,r,2,border_radius=4)
  word('bold',k,*r.center,gold,'center')
  x=word('body',label,r.right+12,y).right+space
 return x

def footer(v,room):
 rule(0,1350,2560,90,deep)
 rule(26,1358,2508)
 if room: commands=[('Enter','Listen on'),('2','Previous'),('L','Read in ledger'),('Esc','Leave table')]
 elif v.docked: commands=[('Z','Chart'),('R','Repair'),('V','Sound'),('Esc','Leave')]
 else: commands=[('Up / Down','Reef'),('Left / Right','Steer'),('Space','Anchor'),('Z','Change view')]
 keys(commands,40,1396,36)
 keys([('M','Map'),('I','Cabin'),('H','Hold'),('P','Rations')]+([] if room else [('L','Ledger')]),1164,1396,30)
 keys([('F5','Save'),('F11','Full screen')],2140,1396,26)

def border():
 r=d.chart_rect
 for n,c in [(40,rim),(35,(79,76,53)),(6,rim),(3,gold)]:
  pygame.draw.rect(out,c,r.inflate(2*n,2*n),2)
 for x in (r.x-21,r.right+21):
  for y in (r.y-21,r.bottom+21):
   crest(x,y,17)
 for x in range(0,r.w+1,15):
  for y,dy in [(r.y,-1),(r.bottom,1)]:
   h=7 if x%90==0 else 3
   rule(x+r.x,y-5-h if dy<0 else y+5,2,h,rim)
 for i in range(0,r.h+1,14):
  w=7 if i%84==0 else 3
  rule(r.x-5-w,r.y+i,w,2)
  rule(r.right+5,r.y+i,w,2)

def view(v,coast):
 # Reuse the game's live chart and sidebar. The rail and the chart surround are a study.
 r=d.chart_rect
 for rect in (Rect(0,90,2028,42),Rect(0,1308,2028,42),Rect(0,132,72,1176),Rect(1962,132,66,1176)):
  out.fill(blue,rect)
 border()
 # Retain degree readings on the new scale.
 original_ink=ui.INK
 ui.INK=gold
 scale=ui.DegreeScale(r,fonts)
 scale.draw(out,bounds)
 ui.INK=original_ink
 if v.docked:
  title='Port of '+v.docked.name
  sub='Kingdom of England'
  group=[('T','Go ashore'),('E','Cast off')]
 else:
  title='At the helm'
  sub='Cog   ·   Full sail'
  group=[('C','Read water'),('W','Bowlines'),('R','Repair')]
 w=1000 if not v.docked else 802
 y=170 if coast else 1149
 rect=Rect(107,y,w,123)
 pygame.draw.rect(out,deep,rect)
 pygame.draw.rect(out,rim,rect,3)
 pygame.draw.rect(out,(72,83,70),rect.inflate(-12,-12),1)
 crest(165,y+61,31)
 word('speech',title,215,y+42,gold)
 word('italic',sub,216,y+82,muted)
 rule(478,y+30,2,62)
 keys(group,509,y+61,22)

def backroom(v):
 r=d.chart_rect
 out.blit(surface((2004,1260),33,'cloth'),(15,90))
 x=60
 for k,label in inn.tabs:
  w=fonts['body'].size(label)[0]+60
  word('body',label,x+w//2,157,gold if k=='inn' else cream,'center')
  if k=='inn':rule(x+7,188,w-14,4,gold)
  x+=w
 word('body','Leave',1946,157,muted,'midright')
 rule(66,193,1898)
 art=inn.back_room(inn.painting_name(v,v.docked.name))
 out.blit(pygame.transform.smoothscale(art,(550,754)),(76,232))
 pygame.draw.rect(out,rim,(71,227,560,764),3)
 x=687
 word('heading','London   /   The inn',x,256,gold)
 word('market_title','The back room',x-3,318)
 word('italic','Common room',1930,311,muted,'midright')
 rule(x,367,1250)
 for i,row in enumerate(inn.rows(v,())):
  y=415+77*i
  if not i:rule(x-12,y-36,1272,72,(41,73,78))
  icon=d.large_icons.get(row.icon) or d.icons[row.icon]
  out.blit(icon,icon.get_rect(midleft=(x+10,y)))
  word('bold',row.name,x+84,y)
  word('italic',row.cells[0][1],x+323,y,muted)
  word('body',row.buttons[0].label+' coins',x+910,y,gold,'midright')
  word('body',row.yours or 'Wait',x+1220,y,muted,'midright')
  rule(x,y+38,1250,1)
 y=1034
 for j,line in enumerate(inn.greeting(v,())[:2]):
  font='body' if j==0 else 'italic'
  for part in ui.wrap(fonts[font],line,546):
   word(font,part,77,y,cream if not j else muted)
   y+=32
  y+=15
 page=inn.conversation.current
 word('heading','An old seadog’s tale',x,767,gold)
 word('body','Passage 2 of 3',1935,767,muted,'midright')
 word('market_title',page.title,x-3,836)
 word('narration',page.direction,x,921,gold)
 y=998
 for line in ui.wrap(fonts['speech'],'“'+page.words+'”',1225):
  word('speech',line,x,y)
  y+=50
 rule(x,1188,1250)
 keys([('1','Listen on'),('2','Previous'),('L','Read in ledger')],x,1254,60)

def show(canvas,v,name):
 global out
 out=canvas.copy()
 header(v)
 if name=='story':backroom(v)
 else:view(v,name.removesuffix("-bare")=="coast")
 footer(v,name=='story')
 assert pygame.image.tobytes(out.subsurface(d.sidebar_rect),'RGB')==pygame.image.tobytes(canvas.subsurface(d.sidebar_rect),'RGB')
 for img,suffix in [(out,''),(canvas,'-current')]:
  subprocess.run(['convert','-size','2560x1440','-depth','8','rgb:-','-quality','92',str(root/(name+suffix+'.webp'))],input=pygame.image.tobytes(img,'RGB'),check=True)
def key(k):
 return pygame.event.Event(pygame.KEYDOWN,key=k,mod=0)
class Shots:
 window=None
 count=0
 def begin(self,v):
  v.vessel=COG
  v.crew=10
  v.hold.coins=1432
  v.account.deposit=650
  v.hours=14
  v.heading=38
  v.anchored=False
  v.sail=3
  v.begun=True
  v.speed=COG.full_way*.78
  v.notice="South-east with the tide. The North Foreland falls astern."
 def frame(self,v,events):
  self.count+=1
  i=self.count
  if i in (38,78,130,142,145):
   name={38:'sea',78:'coast',130:'harbour',142:'inn',145:'story'}[i]
   canvas=pygame.display.get_surface()
   if name!='inn':show(canvas,v,name)
  if i==38:return [key(pygame.K_z)]
  if i==78:
   v.position=Vector2(v.chart.ports[0].position)
   v.hours=20
   v.at_table=lambda *a:'seadog'
   v.tales=[t['title'] for t in LORE['tales'][1:]]
   return [key(pygame.K_e),key(pygame.K_t)]
  if i==130:return [key(pygame.K_t)]+[key(pygame.K_RIGHT)]*3+[key(pygame.K_RIGHTBRACKET)]
  if i==142:return [key(pygame.K_b),key(pygame.K_1)]
  if i==145:return [pygame.event.Event(pygame.QUIT)]
  return []
 def finish(self,fps):pass
if __name__ == '__main__':
 main.main(seas.NARROW_SEAS, Shots())
