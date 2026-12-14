"""Small painted marks for the ship's purse, counting house and promissory note."""
from functools import lru_cache

import pygame as pg


@lru_cache(None)
def emblem(kind):
    art = pg.Surface((52, 52), pg.SRCALPHA)
    dark = '#22130e'
    gold = '#edac43'
    glint = '#ffe49a'
    shade = '#8d4a19'
    ivory = '#fff1c8'
    tan = '#c69a62'

    def box(c, x, y, w, h):
        art.fill(c, (x, y, w, h))

    def disc(c, x, y, radius):
        pg.draw.circle(art, c, (x, y), radius)

    def shape(c, *pts):
        pg.draw.polygon(art, c, pts)

    if kind == 'purse':
        # Ruched leather and the florin at the mouth of the purse.
        shape(dark, (9,3),(20,6),(26,1),(32,5),(42,3),(34,16),(44,30),(44,43),(30,49),(7,44),(4,30),(16,16))
        shape('#b56324',(13,6),(21,9),(26,4),(32,8),(39,6),(31,16),(18,16))
        shape('#f6b44d',(13,6),(21,9),(21,15))
        shape('#713011',(29,14),(33,7),(38,6))
        for c,r in [(dark,(3,18,42,32)),('#85401c',(5,19,38,28)),('#c36b26',(6,18,33,26)),
                    ('#e89432',(8,18,25,22)),('#ffbd56',(10,21,11,14))]:
            pg.draw.ellipse(art,c,r)
        shape(shade,(10,28),(17,16),(22,17))
        shape('#a44a16',(30,18),(36,31),(26,18))
        box(dark,14,12,22,7)
        box(gold,15,13,20,4)
        box(glint,16,13,14,2)
        for x,y in [(38,35),(30,41),(43,42)]:
            for c,r in [(dark,8),(shade,7),(glint,6),('#e99b1c',4)]:
                disc(c,x,y,r)
            box(glint,x-2,y-3,2,5)
    elif kind == 'bank':
        box(dark,4,16,44,31)
        box('#523121',7,19,38,23)
        for x in (8,18,28,38):
            box(tan,x,20,6,20)
            box(ivory,x,20,3,18)
            box(gold,x-1,20,8,3)
            box('#926028',x-1,23,8,2)
            box(glint,x-1,37,8,3)
        shape(dark,(1,15),(26,1),(51,15),(51,21),(1,21))
        shape(glint,(3,16),(26,4),(49,16))
        shape(shade,(10,16),(26,8),(42,16))
        disc(glint,26,13,3)
        for x,y,w in [(3,17,46),(5,40,42),(1,45,50)]:
            box(dark,x-1,y-1,w+2,6)
            box(gold,x,y,w,4)
            box(ivory,x,y,w,2)
    elif kind == 'debt':
        box(dark,8,6,36,39)
        box(tan,10,8,32,34)
        box(ivory,13,9,26,30)
        for x,y,w in [(5,3,42),(3,37,38)]:
            pg.draw.rect(art,dark,(x-2,y-2,w+4,13),border_radius=6)
            pg.draw.rect(art,tan,(x,y,w,9),border_radius=4)
            box(ivory,x+2,y+1,w-5,4)
            disc(shade,x+3,y+5,3)
        for y,w in [(16,19),(21,14),(26,18),(31,9)]:
            box('#915936',16,y,w,2)
        shape('#c32f22',(32,35),(29,51),(37,46),(46,51),(43,35))
        for c,r in [(dark,13),('#9b1d13',11),('#f25635',9),('#b72517',7)]:
            disc(c,38,34,r)
        box(ivory,32,32,12,4)
    else:
        raise ValueError(kind)
    return art
