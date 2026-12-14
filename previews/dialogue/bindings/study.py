"""Render alternate bindings and a pilot's chart without changing live UI assets."""
import math
import os
from pathlib import Path
import sys

os.environ['AGAINST_THE_CURRENT_TEST_4X'] = '1'
root = Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent / 'finishes'))
import render
import numpy as np
import pygame
from pygame import Rect
import ledger_ui as ledger
import ui
from sailing import LORE

render.root = root
pygame.display.init()
pygame.font.init()
pygame.display.set_mode((1,1))
v = render.docked('London', 992)
v.hours = 184
v.news = [(179,'rumour',"An old seadog's tale, The Alderney Race: " + LORE["tales"][0]["words"]),
          (174,'rumour','A merchant from Brugge says ale sells there for 18, 6 more than it costs in London.'),
          (162,'news','A sailor at the inn brings word: Fire swept through Visby, and 300 died.'),
          (155,'ventures',"The Saint Anne came into Bristol with a full hold of wine from Harfleur."),
          (148,'rumour',LORE['sailors'][1]['words']),
          (139,'rumour',"An old seadog's tale, The wreck that waited: " + LORE['tales'][3]['words']),
          (126,'news','On the quay at Southampton: A new shipyard has opened.'),
          (113,'secret','The merchants of Brugge have brought out their finest cloth.'),
          (105,'rumour',LORE['sailors'][2]['words']),
          (94,'rumour',"An old seadog's tale, The winter of the east wind: "+LORE['tales'][4]['words']),
          (80,'news','A sailor at the inn brings word: The grain harvest has failed at Riga.'),
          (72,'ventures','A letter from the house’s factor at London: The Mary made port before the gale.'),
          (61,'rumour',LORE['sailors'][0]['words']),
          (44,'rumour','A merchant from Calais says wool sells there for 32, 5 more than it costs in London.')]
desk = ui.Desk()
book = ledger.LedgerPanel(desk)
book.page = 'News'
f = desk.fonts
W,H = 2240,1400
mid = W//2
rng = np.random.default_rng(16)

def arr(a):
    return pygame.surfarray.make_surface(a.clip(0,255).astype('uint8').transpose(1,0,2))

def dots(s, c, pt, radius):
    pygame.draw.circle(s,c,pt,radius)

def star(s,centre,r,n=8):
    x,y=centre
    for i in range(n):
        d=pygame.Vector2(0,-1).rotate(i*360/n)
        q=pygame.Vector2(x,y)
        length=r*(1 if i%2==0 else .66)
        for side,ink in [(-1,(149,58,35)),(1,(244,214,138))]:
            tri=[q,q+d*length,q+d.rotate(side*180/n)*(.27*r)]
            pygame.draw.polygon(s,ink,tri)
            pygame.draw.polygon(s,(76,48,29),tri,1)
    dots(s,(84,44,21),centre,int(r*.08))
    dots(s,(255,213,122),centre,int(r*.045))

def deskwood():
    x=np.arange(W)
    y=np.arange(H)[:,None]
    rings=np.sin(.59*y+np.sin(.014*y+.003*x)*3+np.sin(x*.006)*.65)
    a=rng.normal(0,3,(H,W))+rings*3+rng.normal(0,3,(H,1))+8*np.cos(y*.032)
    a-=(y%210<6)*18
    a-=np.clip(16*((x/mid-1)**2+(y/700-1)**2),0,20)
    s=arr(np.array([69,40,25])+a[:,:,None])
    return s

deskart=deskwood()
ink=(60,39,26)
brass=(203,151,72)
lit=(250,211,137)
bronze=(103,62,29)
wine=(130,41,27)

def corner(s,x,y,dx,dy):
    def at(a,b):return (x+a*dx,y+b*dy)
    for k,c in [(0,bronze),(2,lit),(4,brass)]:
        pygame.draw.polygon(s,c,[at(k,k),at(110-k,k),at(103-k,15-k),at(54,22-k),at(42,42),
                                  at(22-k,54),at(15-k,103-k),at(k,110-k)])
    for a,b in [(11,76),(76,11),(18,18)]:
        dots(s,bronze,at(a,b),6)
        dots(s,lit,at(a-1,b-1),4)
    pygame.draw.lines(s,bronze,False,[at(12,57),at(15,35),at(35,15),at(57,12)],2)

def paper():
    s=pygame.Surface((2000,1110))
    for i in [0,1]:
        page=render.surface((1000,1110),44+i,'linen')
        s.blit(pygame.transform.flip(page,i,False),(i*1000,0))
    ledger.PARCHMENT=(243,231,201)
    ledger.PARCHMENT_SHADE=(230,209,165)
    ledger.INK_SOFT=(86,63,45)
    book.draw_entries(s,Rect(0,0,1000,1110),Rect(1000,0,1000,1110),v,(-1,-1))
    return s

pages=paper()
def binding(name,leather,accent,*,spread=None,volume=None,fine=False):
    s=deskart.copy()
    # Broad leather boards, raised edges and a shadow under the page block.
    for i in range(24,0,-1):
        pygame.draw.rect(s,(24+i//2,13+i//3,8+i//4),Rect(53-i,114-i,2134+i*2,1210+i*2),border_radius=30)
    for i,label in enumerate(ledger.PAGES if volume in (None,"ledger") else ()):
        x=145+i*240
        selected=label=='News'
        tab=Rect(x,26 if selected else 43,225,96)
        pygame.draw.rect(s,(36,19,12),tab.inflate(6,6),border_radius=12)
        pygame.draw.rect(s,accent if selected else leather,tab,border_radius=10)
        pygame.draw.rect(s,brass if selected else (143,105,66),tab.inflate(-12,-12),2,border_radius=8)
        ui.text(s,f['bold'],label,(tab.centerx,tab.y+32),lit if selected else (244,222,179),'center')
    for i in (0,1):
        x=47+i*1076
        board=Rect(x,95,1070,1212)
        pygame.draw.rect(s,(28,12,8),board.inflate(12,12),border_radius=18)
        pygame.draw.rect(s,leather,board,border_radius=15)
        for k,c in [(2,tuple(min(255,a+38) for a in leather)),(8,(40,23,14)),(15,brass),(21,bronze)]:
            pygame.draw.rect(s,c,board.inflate(-2*k,-2*k),2,border_radius=12)
        for y in range(130,1288,14):
            pygame.draw.line(s,lit if name=='saddle' else bronze,(x+29 if i==0 else x+1040,y),
                             (x+29 if i==0 else x+1040,y+7),2)
    spine=Rect(mid-34,89,68,1228)
    pygame.draw.rect(s,leather,spine,border_radius=14)
    for x in range(-32,33):
        tone=int(27*math.cos(x/12))
        pygame.draw.line(s,tuple(max(0,c+tone) for c in leather),(mid+x,101),(mid+x,1300))
    # Light catches the raised grain differently along each board.
    pixels=pygame.surfarray.pixels3d(s)
    crop=pixels[48:2192,96:1306]
    grain=rng.normal(0,6,crop.shape[:2])
    grain+=np.repeat(np.repeat(rng.normal(0,3,(536,303)),4,axis=0),4,axis=1)[:,:1210]
    crop[:]=np.clip(crop+grain[:,:,None],0,255)
    del crop,pixels
    # Fan the signatures out towards the boards. The edges arc toward the sewing.
    for i in (0,1):
        sign=1 if i else -1
        for layer in range(28,0,-1):
            top=[]; bottom=[]
            for j in range(0,1001,8):
                bend=int(28*math.exp(-j/40)-7*math.sin(math.pi*j/1000))
                x=mid+sign*(j+round(layer*.9*j/1000))
                top.append((x,150+bend-layer//3))
                bottom.append((x,1261+bend+round(layer*(.4+.6*j/1000))))
            shade=int(rng.integers(132,207))
            if fine:
                shade=int(rng.integers(170,238))
            pygame.draw.polygon(s,(shade,shade-24,shade-54),top+bottom[::-1])
    # Cast light down into the gutter and across the turned outer edges.
    a=pygame.surfarray.array3d(spread if spread is not None else pages).astype('float32')
    distance=np.abs(np.arange(2000)-999.5)
    shade=(1-.48*np.exp(-distance/29)-.14*np.exp(-distance/95)
           +.035*np.exp(-((distance-160)/95)**2)-.08*np.exp(-(1000-distance)/20))
    a*=shade[:,None,None]
    leaf=pygame.surfarray.make_surface(a.clip(0,255).astype('uint8'))
    for i,d in enumerate(distance):
        bend=round(28*math.exp(-d/40)-7*math.sin(math.pi*d/1000))
        s.blit(leaf,(120+i,150+bend),Rect(i,0,1,1110))
    pygame.draw.line(s,(55,31,16),(mid,178),(mid,1288),3)
    if name=='saddle' or (volume and not fine):
        for y in range(222,1270,62):
            for d in (-17,17):
                dots(s,ink,(mid+d,y+d),6)
            for dx,c in [(3,ink),(0,(207,171,108)),(-1,(255,226,169))]:
                pygame.draw.line(s,c,(mid-17+dx,y-17),(mid+17+dx,y+17),4)
    else:
        for x,dx in [(50,1),(2189,-1)]:
            for y,dy in [(98,1),(1304,-1)]:
                corner(s,x,y,dx,dy)
        for y in (244,464,707,959,1187):
            pygame.draw.line(s,bronze,(mid,y),(mid,y+48),5)
            pygame.draw.line(s,(210,172,111),(mid-1,y),(mid-1,y+46),2)
        if name!='ledger-fine' and volume!='game':
            x=2062 if name=='oxblood' or volume else 126
            pygame.draw.polygon(s,accent,[(x,112),(x+50,112),(x+50,301),(x+25,279),(x,301)])
            for k in (6,44):pygame.draw.line(s,brass,(x+k,119),(x+k,293),2)
            star(s,(x+25,217),18)
        if name=='marine' or fine:
            for y in (430,910):
                pygame.draw.rect(s,bronze,(2140,y,88,60),border_radius=9)
                pygame.draw.rect(s,brass,(2146,y+5,76,50),border_radius=7)
                pygame.draw.rect(s,leather,(2152,y+11,54,38),border_radius=3)
                dots(s,lit,(2213,y+30),5)
    if volume:
        return s
    render.export(s,name)

if __name__=='__main__':
    binding('oxblood',(97,32,24),(145,36,26))
    binding('saddle',(143,77,34),(92,44,18))
    binding('marine',(19,53,64),(31,86,88))
