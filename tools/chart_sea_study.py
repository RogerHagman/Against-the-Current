"""Normal sailing scale on the same retraced passage as sea_study.py.

Run .venv/bin/python tools/chart_sea_study.py previews/Chart-sea-4x.mp4
"""
import os
import subprocess
import sys

import numpy as np
import pygame as pg

import sea_study as study
import seaway
import seas
import sailing
import ships
import shipyard
import ui
from chart_blocks import Blocks
from terrain import Camera, FINE, PAINT_PIXEL, TILE, chart_point

SIZE = (1280, 894)
WIDTH, HEIGHT = (n // PAINT_PIXEL for n in ui.CHART_VIEW)


def passage(fonts):
    sea = next(s for s in seas.SEAS if s.key == 'north_sea')
    assert seas.TEST_4X and sea.chart_file.name == 'north_sea_4x.txt'
    chart = sailing.chart_for(sea)
    blocks = Blocks(chart, ui.chart_fonts(fonts), cache=False)
    camera = Camera(blocks.size, ui.CHART_VIEW, sea.bounds)
    camera.follow(study.position(study.SECONDS))
    left, top = camera.offset
    camera.follow(study.position(0))
    assert top == camera.offset[1] == 0
    strip = pg.Surface((ui.CHART_VIEW[0]+camera.offset[0]-left, ui.CHART_VIEW[1]))
    blocks.draw(strip, (left, top))
    art = pg.surfarray.array3d(strip)[::PAINT_PIXEL, ::PAINT_PIXEL].swapaxes(0,1).copy()
    depth = np.zeros(art.shape[:2], dtype='f')
    for i, colour in enumerate(sea.water['deep']):
        depth[(art == colour).all(axis=2)] = (1, .83, .55, .22)[i]

    # Sample the actual northerly fetch in every tile, including the open northern edge.
    reach = seaway.SEA['fetch']*chart.size[0]/(sea.bounds[2]-sea.bounds[0])
    x0 = left//TILE - 1
    grid = np.zeros((chart.size[0]-x0, HEIGHT//FINE+2, 3), dtype='uint8')
    for i, j in np.ndindex(grid.shape[:2]):
        x = i+x0
        if not chart.is_land(x,j):
            length, ocean = seaway.fetch(chart,pg.Vector2(x+.5,j+.5),pg.Vector2(0,-1),reach)
            grid[i,j,:2] = round(255*seaway.height(1,length,reach,False)), 255*ocean
    surface = pg.surfarray.make_surface(grid)
    exposure = pg.transform.smoothscale(surface, tuple((n-1)*FINE for n in surface.get_size()))
    field = pg.surfarray.array3d(exposure).swapaxes(0,1).astype('f')/255
    x = left//PAINT_PIXEL-x0*FINE-FINE//2
    field = np.pad(field[:,x:x+art.shape[1],:2], ((FINE//2,0),(0,0),(0,0)),mode='edge')[:HEIGHT]
    return chart, camera, reach, left, art, depth, field, shipyard.art('cog')


def frame(t, fonts, scene):
    chart, camera, reach, left, art, depth, field, cog = scene
    strength, ocean, rise = study.course(t,chart,reach)
    pos = study.position(t)
    camera.follow(pos)
    px, py = camera.to_view(chart_point(pos))
    offset = (camera.offset[0]-left)//PAINT_PIXEL
    patch = np.s_[:, offset:offset+WIDTH]
    sea = field[patch]
    s = (strength*sea[:,:,0]+seaway.SEA['swell']*sea[:,:,1])/3.6
    # Keep only the long waves and grouped whitecaps at this distance.
    y, x = np.ogrid[:HEIGHT,:WIDTH]
    x = (x.astype('f')+offset+left//PAINT_PIXEL)*4
    y = y.astype('f')*4
    y = y + 3.8*(np.sin(.036*x+.044*y-.83*t)+.65*np.sin(.061*x-.073*y+.8*t))
    cross = np.sin(.013*x-.023*y+.96*t)+.64*np.sin(.028*x+.009*y-.68*t)
    y = y + 7*cross + 4*np.sin(.007*x+.015*y-.52*t+cross)
    long = np.sin(.017*x+.087*y-2*t)+.57*np.sin(-.026*x+.105*y-2.26*t)
    swell = np.sin(.009*x+.054*y-1.6*t+.38*long)
    wave = .62*long+.68*sea[:,:,1]*swell
    chop = np.sin(.074*x+.22*y-3.3*t+.82*long)+.7*np.sin(-.052*x+.33*y-3.84*t)
    z = wave+.18*chop
    light = .55*z+.64*np.gradient(z,axis=0)
    crest = .72*long+.32*sea[:,:,1]*swell+.23*chop+.19*cross
    foam = study.smooth((crest-1.97+1.01*s)*3.2)*study.smooth((s-.24)*2.1)
    tone = (.23-.33*s)+(.11+.75*s)*light
    base = art[patch].astype('f')
    tint = np.array([22,73,90],dtype='f')+tone[...,None]*np.array([17,41,38],dtype='f')
    tint += (np.array([196,224,210],dtype='f')-tint)*foam[...,None]*.82
    pixels = base+(tint-base)*depth[patch][...,None]
    surface = pg.surfarray.make_surface(pixels.clip(0,255).astype('uint8').swapaxes(0,1))
    view = pg.transform.scale(surface,ui.CHART_VIEW)

    ships.next_frame()
    reef = study.smooth((t-18)/4)+study.smooth((t-24)/4)
    trim = ships.Trim(round((.75-.25*reef)*32)/32,heel=5+round(reef*2))
    wind = pg.Vector2(0,strength)
    hull, anchor = cog.sprite(180,wind,ships.rig_frame(t,trim),trim=trim)
    heights = wave[py//PAINT_PIXEL, px//PAINT_PIXEL-15:px//PAINT_PIXEL+16]*rise
    pitch = heights[-7:].mean()-heights[:7].mean()
    point = pg.Vector2(px,py-2*heights.mean())
    cog.draw_wake(view,point,180,.82-.23*reef,t)
    center = (pg.Vector2(hull.get_size())/2-anchor).rotate(-pitch)
    hull = pg.transform.rotate(hull,pitch)
    view.blit(hull,hull.get_rect(center=point+center))
    canvas = pg.Surface(SIZE)
    canvas.blit(pg.transform.smoothscale(view,(SIZE[0],796)),(0,0))
    study.draw_readings(canvas,fonts,strength,ocean,rise)
    return canvas


if __name__ == '__main__':
    os.environ.setdefault('SDL_VIDEODRIVER','dummy')
    pg.display.init()
    pg.font.init()
    pg.display.set_mode((1,1))
    fonts = ui.load_fonts()
    scene = passage(fonts)
    if len(sys.argv)>2:
        for t in map(int,sys.argv[2:]):
            pg.image.save(frame(t,fonts,scene),f'{sys.argv[1]}-{t}.png')
    else:
        with subprocess.Popen(['ffmpeg','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24',
                               '-s','1280x894','-r',str(study.FPS),'-i','-','-c:v','libx264','-crf','16',
                               '-pix_fmt','yuv420p','-movflags','+faststart',sys.argv[1]],stdin=subprocess.PIPE) as encoder:
            for i in range(study.FPS*study.SECONDS):
                encoder.stdin.write(pg.image.tobytes(frame(i/study.FPS,fonts,scene),'RGB'))
        sys.exit(encoder.returncode)
