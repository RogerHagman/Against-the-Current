"""Close water on the retraced North Sea. Run with an output MP4 path, or a PNG prefix and seconds.

The camera follows a scripted westward passage under a northerly wind.
The sea at the keel uses the game rules. Blend the rendering across tile
boundaries so the edge of an island's shelter is visible ahead of the ship.
"""
import os
from pathlib import Path
import subprocess
import sys

import numpy as np
import pygame as pg

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["AGAINST_THE_CURRENT_TEST_4X"] = "1"
import close
import sailing
import seas
import shipyard
import weather
import seaway
import ships
import ui

W, H = 428, 208
FPS, SECONDS = 30, 34
PAD = 24  # draw beyond the viewport for displaced wave tops
Y, X = np.mgrid[-PAD:H+PAD, :W].astype('f')
VIEW = slice(PAD, PAD+H)
LEFT, TOP = 400, 16  # origin of the strip of close-view chunks
CELL = close.CELL
TRACK = 22.25


def position(t):
    # Lose way as the crew reefs. Keep the shot on the same traced strip.
    dt = max(0, t-18)
    distance = .69*min(t,18) + .25*dt + .88*(1-np.exp(-dt/2))
    return pg.Vector2(427.25-distance, TRACK)


def coast():
    sea = next(s for s in seas.SEAS if s.key == 'north_sea')
    assert seas.TEST_4X and sea.chart_file.name == 'north_sea_4x.txt'
    chart = sailing.chart_for(sea)
    view = close.CloseView(chart, None)
    strip = pg.Surface((40*CELL, 16*CELL))
    for j in range(2):
        for i in range(5):
            key = LEFT//close.CHUNK+i, TOP//close.CHUNK+j
            view.paint_chunk(*key)
            strip.blit(view.chunks[key][0], (i*close.CHUNK_ART, j*close.CHUNK_ART))
    land = pg.surfarray.array3d(strip).swapaxes(0,1)
    depth = np.zeros(land.shape[:2], dtype='f')
    for idx, colour in enumerate(sea.water['deep']):
        depth[(land==colour).all(axis=2)] = 1-.22*idx

    west, _, east, _ = sea.bounds
    reach = seaway.SEA['fetch']*chart.size[0]/(east-west)
    field = np.zeros((40,16,3), dtype='uint8')
    for x in range(40):
        for y in range(16):
            point = pg.Vector2(LEFT+x+.5,TOP+y+.5)
            if not chart.is_land(int(point.x),int(point.y)):
                length, ocean = seaway.fetch(chart, point, pg.Vector2(0,-1), reach)
                field[x,y,:2] = round(255*seaway.height(1,length,reach,False)), 255*ocean
    # Interpolate neighbouring tile centres, retaining the hard land mask.
    large = pg.transform.smoothscale(pg.surfarray.make_surface(field),(39*CELL,15*CELL))
    exposure = pg.surfarray.array3d(large).swapaxes(0,1).astype('f')/255
    return chart, reach, land, depth, exposure, shipyard.art('cog')


def unit(x):
    return np.clip(x, 0, 1)


def smooth(x):
    x = unit(x)
    return x*x*(3-2*x)


def course(t, chart, reach):
    pos = position(t)
    assert not chart.is_land(int(pos.x),int(pos.y))
    length, ocean = seaway.fetch(chart,pos,pg.Vector2(0,-1),reach)
    strength = .68 + .99*smooth((t-8)/11)
    strength += .56*smooth((t-19)/4) + .77*smooth((t-25)/5)
    return strength, ocean, seaway.height(strength,length,reach,ocean)


def water(t, rise, ocean, offset):
    # Cross seas. Moving in ship coordinates keeps crests passing the hull.
    s = rise/2.12
    gale = smooth((rise-2.27)/.56)
    storm = smooth((rise-2.83)/.77)
    x = X + offset
    y = Y
    # Bend the fronts at several scales so crossing waves do not form a lattice.
    bend = np.sin(.036*x+.044*y-.83*t) + .65*np.sin(.061*x-.073*y+.8*t)
    y = y + 3.8*bend + 1.4*np.sin(.13*x+.19*y-2.7*t+bend)
    long = np.sin(.017*x+.087*y-2.0*t) + .57*np.sin(-.026*x+.105*y-2.26*t)
    swell = np.sin(.009*x+.054*y-1.6*t+.38*long)
    wave = .62*long + .68*ocean*swell
    chop = np.sin(.074*x+.22*y-3.3*t+.82*long) + .7*np.sin(-.052*x+.33*y-3.84*t)
    ripple = np.sin(.18*x+.63*y-5.3*t+chop) + .72*np.sin(-.22*x+.85*y-6.1*t+.6*long)
    fine = np.sin(.32*x+1.53*y-8.3*t+ripple) + .65*np.sin(-.53*x+1.92*y-9.2*t+chop)
    # Steepen the lit edge. Displace the texture with the long waves.
    z = wave + .22*chop + .055*ripple
    lift = (np.minimum(s,1.08)**1.65)*10 + 3*gale + 3*storm
    front = np.sin(.017*x+.087*Y-2*t) + .55*np.sin(.009*x+.054*Y-1.6*t)
    sample = Y + PAD + np.minimum(lift,13)*front*.42
    row = np.clip(np.floor(sample).astype(int), 0, H+2*PAD-2)
    slope = (np.roll(z, -1, 0)-np.roll(z, 1, 0))*4
    light = .42*z + .62*slope + .12*ripple + .085*fine
    flash = smooth((light+.18*fine-.78)*3)
    # A broken white lip with trailing, aerated water on the back of a crest.
    crest = .72*long+.32*ocean*swell+.29*chop+.14*ripple
    foam = smooth((crest-2.05+.95*np.minimum(s,1.43)+.16*fine)*4)*smooth((s-.33)*2.6)
    # Wind strips foam from breaking crests into narrow downwind streaks.
    streaks = np.sin(.55*x+.5*y-5.8*t+1.1*bend+.72*ripple) + .58*np.sin(1.33*x+.29*y-8*t+chop)
    spindrift = smooth((streaks+.22*fine-.57)*1.5)*smooth((crest+.28*chop+.25)*.87)
    foam = np.maximum(foam, spindrift*(.17*gale+.26*storm))
    glint = smooth((.37*ripple+.32*fine+.42*light-1.02)*6)
    sun = np.exp(-((x-470+Y*.29+25*chop)/95)**2)
    tone = .45+.12*sun-.17*s + light*(.07+.5*s) + flash*(.025+.26*s)
    # Ink, petrol blue and jade, picking up pale sky in the facets.
    ramp = np.array([(10,39,58),(14,59,78),(21,84,100),(32,111,122),
                     (55,143,147),(95,171,166),(164,205,192)], dtype='f')
    a = unit((tone+.32)/1.68)*5.99
    k = a.astype(int)
    rgb = ramp[k]+(ramp[k+1]-ramp[k])*(a-k)[...,None]
    # A slate sky replaces the bright reflections as the wind rises.
    rgb *= 1-(.11*gale+.20*storm)[...,None]*np.array([.85,1,.48],dtype='f')
    white = np.maximum(foam, glint*(.09+.59*sun))
    rgb += (np.array((237,244,218),dtype='f')-rgb)*white[...,None]
    low = np.take_along_axis(rgb, row[...,None], axis=0)
    high = np.take_along_axis(rgb, (row+1)[...,None], axis=0)
    rgb = low + (high-low)*unit(sample-row.astype('f'))[...,None]
    # Heave and pitch follow the water sampled along the keel.
    heights = (wave*lift)[PAD+125, 180:249]
    heave = heights.mean()
    pitch = (heights[-18:].mean()-heights[:18].mean())*.52
    return rgb, heave, pitch, ripple, fine


def frame(t, fonts, scene):
    chart, reach, land, depth, exposure, cog = scene
    strength, ocean, rise = course(t,chart,reach)
    ox = round((position(t).x-LEFT)*CELL)-W//2
    oy = round((TRACK-TOP)*CELL)-125
    patch = np.s_[oy:oy+H,ox:ox+W]
    x, y = ox-CELL//2, oy-CELL//2-PAD
    field = exposure[y:y+H+2*PAD,x:x+W]
    local = field[:,:,0]*strength + field[:,:,1]*seaway.SEA['swell']
    rgb, heave, pitch, ripple, fine = water(t,local,field[:,:,1],ox)
    dx = X-W//2
    dy = Y-125+heave+dx*pitch*.01745
    shadow = unit(1-(dx/40)**2-((dy-3+ripple)/10)**2)
    rgb *= (1-.52*shadow[...,None])
    wake = abs(dy)-(.17*(dx+32)+1.4*ripple+.7*fine)
    white = unit(1-abs(wake)/3+.23*fine)*unit((dx+34)/12)*unit((127-dx)/140)
    rgb += (np.array([191,224,208],dtype='f')-rgb)*white[...,None]
    base = land[patch].astype('f')
    weight = depth[patch][...,None]
    # The lighter shallows, shoal markings and painted beach stay legible.
    mixed = base + (rgb[VIEW]-base)*weight + 46*weight*(1-weight)
    sea = pg.surfarray.make_surface(mixed.clip(0,255).astype('uint8').swapaxes(0,1))
    canvas = pg.Surface((1280,720))
    canvas.blit(pg.transform.scale_by(sea,close.ART),(0,0))
    ships.next_frame()
    reef = smooth((t-18)/4) + smooth((t-24)/4)
    trim = ships.Trim(round((.75-.25*reef)*32)/32, heel=5+round(reef*2))
    hull, anchor = cog.sprite(180,pg.Vector2(0,strength),ships.rig_frame(t,trim),trim=trim)
    center = (pg.Vector2(hull.get_size())/2-anchor).rotate(-pitch)*close.SHIP_SCALE
    hull = pg.transform.rotate(pg.transform.scale_by(hull,close.SHIP_SCALE),pitch)
    point = pg.Vector2(W//2,125-heave)*close.ART
    canvas.blit(hull,hull.get_rect(center=point+center))

    draw_readings(canvas, fonts, strength, ocean, rise)
    return canvas


def draw_readings(canvas, fonts, strength, ocean, rise):
    canvas = canvas.subsurface((0,canvas.get_height()-98,1280,98))
    state = seaway.state(rise)
    gold, ivory = (225,188,119), (250,237,203)
    canvas.fill((13,32,41), (0,0,1280,98))
    canvas.fill(gold,(0,0,1280,2))
    def label(key, value, x, y, color=ivory, anchor='midleft'):
        ui.text(canvas, fonts[key], value, (x,y), color, anchor)
    label('plate_tiny','NORTH SEA    /    4×',36,29,gold)
    label('body',weather.name_for(strength),36,686)
    label('plate_tiny','NORTHERLY WIND',315,29,gold)
    label('body','Open to ocean swell' if ocean else 'Sheltered by islands',315,686)
    for i, name in enumerate(seaway.NAMES):
        x = 660+131*i
        color = gold if state==i else (155,180,180)
        label('plate_small' if state==i else 'small', name.capitalize(),x,41,color,'center')
        canvas.fill((63,87,92),(x-61,70,122,4))
    limits = (0,*seaway.SEA['states'],3.6)
    part = unit((rise-limits[state])/(limits[state+1]-limits[state]))
    for i in range(state+1):
        canvas.fill(gold,(599+131*i,70,round(122*(part if i==state else 1)),4))


if __name__ == '__main__':
    os.environ.setdefault('SDL_VIDEODRIVER','dummy')
    pg.display.init()
    pg.font.init()
    pg.display.set_mode((1,1))
    fonts = ui.load_fonts()
    scene = coast()
    if len(sys.argv)>2:
        for t in map(int,sys.argv[2:]):
            pg.image.save(frame(t,fonts,scene), f'{sys.argv[1]}-{t}.png')
    else:
        with subprocess.Popen(['ffmpeg','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24',
                               '-s','1280x720','-r',str(FPS),'-i','-','-c:v','libx264','-crf','16',
                               '-pix_fmt','yuv420p','-movflags','+faststart',sys.argv[1]],stdin=subprocess.PIPE) as encoder:
            for i in range(FPS*SECONDS):
                encoder.stdin.write(pg.image.tobytes(frame(i/FPS, fonts, scene),'RGB'))
        sys.exit(encoder.returncode)
