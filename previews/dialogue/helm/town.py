"""Generate the navigable London study from a single visit to the game's port."""
import json
from copy import copy, deepcopy
import ivory as art
from ivory import helm, pg, Rect, ui, main, seas, root, subprocess
from render_helm import port_ui
import market_ui
import inn_dialogue
import book_art
from ledger_ui import LedgerPanel, METEOROLOGICA, RUTTER
from sailing import BINDINGS, BOOK

dest = root/'town'
views = {}
tabs = []
card = Rect(40,199,1954,1126)
board = Rect(15,90,2004,1260)
scene = Rect(83,243,534,732)
titles = dict(port_ui.TABS)
names = {'inn':'The inn', 'bank':'The counting house', 'market':'The market',
         'chandler':'The ship chandler', 'shipwright':'The shipwright',
         'chancery':'The chancery', 'charthouse':'The chart house', 'guildhall':'The guildhall'}


class London(port_ui.PortScreen):
    def rect(self):
        return Rect(177,card.top,1817,card.height)

    def button(self, canvas, rect, button, cursor):
        colour = art.ink if button.enabled else ui.INK_FAINT
        if button.enabled:
            pg.draw.rect(canvas,(239,222,184),rect,border_radius=4)
        pg.draw.rect(canvas,art.bronze if button.enabled else ui.PARCHMENT_EDGE,rect,2,border_radius=4)
        if button.coins:
            icon=self.desk.icons['coin_single']
            canvas.blit(icon,icon.get_rect(midleft=(rect.x+12,rect.centery)))
            ui.text(canvas,self.fonts['bold'],button.label,(rect.right-18,rect.centery),colour,'midright')
        else:
            ui.text(canvas,self.fonts['bold'],button.label,rect.center,colour,'center')


def nav(screen):
    x=62
    tabs.clear()
    for key,label in screen.tabs:
        w=screen.fonts['body'].size(label)[0]+59
        box=Rect(x,119,w,84)
        if key==screen.key:
            art.out.blit(art.paper(*box.size),box)
            art.frame(box,art.metal[:5])
        art.text('body',label,x+w//2,159,art.wine if key==screen.key else art.cream,'center')
        tabs.append([key,label,list(box)])
        x+=w
    art.text('body','Leave',1946,157,art.light,'midright')


def ship_frame(screen,v,ventures,end):
    """Match the painting above with a shallow walnut moulding and brass corner guards."""
    outer=Rect(scene.x-9,end+11,scene.width+18,1305-end-11)
    sea=outer.inflate(-30,-30)
    assert sea.height>=100
    art.out.blit(art.oak(*outer.size),outer)
    art.frame(outer,[art.black,art.bronze,art.light,art.bronze,art.black])
    screen.draw_ship(art.out,v,screen.whole_index(v,ventures,0),sea)
    art.frame(sea.inflate(8,8),[art.black,art.bronze,art.gold,art.light,art.black])
    art.corners(outer)


books=(('charthouse','Meteorologica','book',METEOROLOGICA),
       ('rutter','Pilot’s rutter','rutter',RUTTER))
book_rows=[Rect(687,418+i*108,590,108) for i in range(2)]
edition_tabs=[Rect(1350+i*280,955,270,54) for i in range(2)]
cover_box=Rect(1424,504,368,428)


def book_links(index,fine):
    slug,_,volume,_=books[index]
    links=[[key+('-fine' if fine else ''),title,list(box)]
           for (key,title,_,_),box in zip(books,book_rows)]
    for i,(edition,box) in enumerate(zip(BINDINGS[volume].values(),edition_tabs)):
        links.append([slug+('-fine' if i else ''),edition['name'],list(box)])
    links.append([slug if fine else slug+'-fine','Change binding',list(cover_box)])
    return links


def bookshop(screen,v,fine):
    canvas=art.out
    index=screen.selected['charthouse']
    _,_,volume,book=books[index]
    covers=BINDINGS[volume]
    binding=list(covers)[int(fine)]
    available=[v.book_port()==v.docked.name,v.sells_rutter(v.docked.name)]
    prices=[BOOK['price'],RUTTER['book']['price']]
    # A short shelf list and the first illustrated leaf of the selected work.
    shelf=Rect(687,364,590,270)
    pg.draw.rect(canvas,market_ui.CARD,shelf,border_radius=5)
    pg.draw.rect(canvas,market_ui.BAND,(687,364,590,54))
    art.text('small','Book',708,391,art.soft)
    art.text('small','Book price',1252,391,art.soft,'midright')
    for i,((_,name,flag,_),box) in enumerate(zip(books,book_rows)):
        if i==index:
            canvas.fill((244,215,149),box)
            canvas.fill(art.wine,(box.x,box.y,7,box.h))
        art.rule(box.x,box.y,box.w)
        image=book_art.cover(list(BINDINGS[flag])[int(fine)])
        canvas.blit(pg.transform.smoothscale(image,(70,82)),(708,box.y+13))
        art.text('bold',name,800,box.y+36)
        art.text('italic',['Weather and seasons','Tides and shoals'][i],800,box.y+73,art.soft)
        if available[i]:
            canvas.blit(screen.desk.icons['coin_single'],(1148,box.centery-15))
            art.text('bold',prices[i],1250,box.centery,art.ink,'midright')
        else:
            art.text('italic','No copy',1250,box.centery,art.wine,'midright')
    pg.draw.rect(canvas,ui.PARCHMENT_EDGE,shelf,2,border_radius=4)
    leaf=book['pages'][0]
    art.text('heading','From the first leaf',688,696,art.wine)
    art.rule(688,728,588)
    art.text('speech',leaf['heading'],688,769)
    y=823
    excerpt=leaf['text'].split('. ')[0]+'.' if leaf['figure']=='rose' else leaf['text']
    for line in ui.wrap(screen.fonts['italic'],'“'+excerpt+'”',585):
        art.text('italic',line,688,y,art.soft)
        y+=34
    assert y<=1040
    if leaf['figure']=='rose':
        # The full-page rose's labels collide at this size. Set them in two arcs.
        centre=pg.Vector2(982,1074)
        for radius in (94,99):
            pg.draw.circle(canvas,art.bronze,centre,radius,1)
        labels=[]
        for i,name in enumerate(LedgerPanel.WINDS):
            direction=pg.Vector2(0,-1).rotate(30*i)
            end=centre+direction*(98 if i%3==0 else 89)
            for sign,tint in ((1,art.wine if i%3==0 else art.soft),(-1,art.gold)):
                pg.draw.polygon(canvas,tint,[centre,end,centre+direction.rotate(90*sign)*10])
            if i in (0,6):
                pos=centre+direction*128
                anchor='center'
            else:
                pos=centre+direction*119
                anchor='midleft' if direction.x>0 else 'midright'
            label=art.text('small',name,*pos,art.wine if i%3==0 else art.soft,anchor)
            assert label.collidelist(labels)==-1,name
            labels.append(label)
        art.pin(*map(int,centre),9)
    else:
        LedgerPanel(screen.desk).draw_figure(canvas,leaf['figure'],Rect(707,y+2,550,1218-y))
    screen.draw_footer(canvas,v,screen.rect(),687)
    # The right-hand panel uses the market's card colours and purchase treatment.
    panel=Rect(1306,364,604,901)
    pg.draw.rect(canvas,market_ui.CARD,panel,border_radius=8)
    pg.draw.rect(canvas,ui.BRASS_DARK,panel,3,border_radius=8)
    cx=panel.centerx
    subject=['Weather','Pilotage'][index]
    art.text('heading',subject,cx,408,art.wine,'center')
    for start in [cx-182,cx+95]:
        art.rule(start,408,87)
    title=art.text('speech',book['title'],cx,459,art.ink,'center')
    assert title.width<panel.width-28,title
    image=pg.image.load(book_art.ROOT/'covers'/f'{binding}.png')
    pg.draw.rect(canvas,art.soft,cover_box.move(4,5).inflate(9,9))
    canvas.blit(pg.transform.smoothscale(image,cover_box.size),cover_box)
    art.frame(cover_box.inflate(10,10),art.metal[:5])
    for i,(edition,box) in enumerate(zip(covers.values(),edition_tabs)):
        active=i==fine
        art.text('bold' if active else 'body',edition['name'],*box.center,
                 art.wine if active else art.soft,'center')
        if active:
            canvas.fill(art.wine,(box.x+12,box.bottom-2,box.w-24,3))
    description=(f"A level {BOOK['study_level']} navigator can study this book for {BOOK['study_days']} days to read the signs of the coming winter."
                 if not index else "A Breton pilot’s guide to the Narrow Seas. Marks tidal races on deck and both races and shoals on the chart table.")
    lines=ui.wrap(screen.fonts['body'],description,540)
    assert len(lines)<=4
    for i,line in enumerate(lines):
        art.text('body',line,cx,1044+i*34,art.ink,'center')
    if fine:
        note=f"Deluxe binding · {covers[binding]['price']} coins once you own the book"
    elif available[index]:
        note=f"Buy  ·  {prices[index]} coins"
    else:
        note='No copy in London this year'
    button=Rect(cx-275,1179,550,62)
    enabled=available[index] and not fine
    pg.draw.rect(canvas,ui.GREEN_INK if enabled else market_ui.BAND,button,border_radius=5)
    pg.draw.rect(canvas,art.bronze,button,2,border_radius=5)
    caption=art.text('small' if fine else 'bold',note,*button.center,art.cream if enabled else art.soft,'center')
    assert caption.width<button.width-8,caption


def interior(screen,v,ventures,fine=False):
    canvas=art.out
    canvas.blit(art.oak(*board.size),board)
    art.frame(board)
    art.corners(board)
    canvas.blit(art.paper(*card.size),card)
    art.etching(card,1760,884,252)
    art.frame(card)
    nav(screen)
    # Use the actual tables, including the current goods, offers, and report pages.
    screen.panel_art=canvas.subsurface(screen.rect()).copy()
    table=canvas.copy()
    helm.draw_port(screen,table,v,ventures,(-1,-1))
    crop=Rect(655,card.top+145,1320,card.h-170)
    if screen.key=='charthouse':
        bookshop(screen,v,fine)
    else:
        canvas.blit(table,crop,crop)
    if screen.lot_sizes and screen.key!='market':
        lots=Rect(1380,card.y+128,560,46)
        canvas.blit(table,lots,lots)
    # Keep the room painting and the keeper's words on the same baseline as the inn.
    portrait=table.subsurface((screen.rect().x+48,card.top+48,*port_ui.SCENE_SIZE))
    canvas.blit(pg.transform.smoothscale(portrait,scene.size),scene)
    art.frame(scene.inflate(18,18))
    art.corners(scene.inflate(18,18))
    words=Rect(63,998,570,308)
    end=screen.draw_speech(canvas,words,v,ventures)
    if screen.key=='shipwright':
        ship_frame(screen,v,ventures,end)
    art.text('heading',v.docked.name+'   ·   '+v.sea.name,687,246,art.wine)
    title=art.text('market_title',names[screen.key],684,300)
    screen.draw_nation(canvas,v,(title.right+42,card.top+76))
    if screen.key in port_ui.SECTIONS:
        for i,(rect,(_,label)) in enumerate(zip(screen.section_rects(),port_ui.SECTIONS[screen.key])):
            # Clear the game's pill controls back to the linen and use a ruled selection.
            canvas.blit(screen.panel_art,rect,rect.move(-screen.rect().x,-card.y))
            chosen=i==screen.sections[screen.key]
            art.text('bold' if chosen else 'body',label,*rect.center,art.wine if chosen else art.soft,'center')
            if chosen:
                canvas.fill(art.wine,(rect.x+4,rect.bottom-3,rect.w-8,3))
    art.rail(1350)
    art.keys([('←  →','Place'),('[  ]','Section'),('↑  ↓','Choose'),('Esc','Leave')],44,1395,38)
    art.divider(1100,1395)
    art.keys([('M','Map'),('I','Cabin'),('H','Hold'),('P','Rations'),('L','Ledger')],1164,1395,30)
    art.divider(2080,1395)
    art.keys([('F5','Save'),('F11','Full screen')],2140,1395,26)


def export(screen,v,ventures,base,key,label,extra=()):
    art.out=base.copy()
    art.header(v,'parchment')
    if key.startswith('tale'):
        art.backroom(v)
        art.footer(v,True)
    else:
        interior(screen,v,ventures,key.endswith("-fine"))
    sidebar=helm.d.sidebar_rect
    assert pg.image.tobytes(base.subsurface(sidebar),'RGB')==pg.image.tobytes(art.out.subsurface(sidebar),'RGB')
    subprocess.run(['convert','-size','2560x1440','-depth','8','rgb:-','-quality','93',str(dest/(key+'.webp'))],
                   input=pg.image.tobytes(art.out,'RGB'),check=True)
    links=[]
    if not key.startswith('tale'):
        for box,(section,name) in zip(screen.section_rects(),port_ui.SECTIONS.get(screen.key,())):
            links.append([screen.key+'-'+section,name,list(box)])
    links.extend(extra)
    views[key]=dict(tab=screen.key,label=label,links=links,
                    weather=f"{v.sky().name}, {v.temperature()}°C. {ui.weather_words(v)}")
    print(key,flush=True)


def town(canvas,v,name):
    if name not in ('story','inn'):
        return
    if name=='inn':
        screen=London(helm.d)
        screen.visit(v)
        ventures=helm.ventures
        for screen.tab,(key,label) in enumerate(screen.tabs):
            for i,(section,title) in enumerate(port_ui.SECTIONS.get(key,[(None,label)])):
                if section:
                    screen.sections[key]=i
                slug=screen.view.replace(':','-')
                links=[]
                rows=screen.layout()[3]
                if slug=='inn-back':
                    links.append(['tale','Listen to the old seadog',list(rows[0])])
                    buy=next(inn_dialogue.choices(screen.dialogue_box(),None,screen.fonts))[0]
                    links.append(['tale','Stand a round',list(buy)])
                if key=='charthouse':
                    for index,(book_id,book_title,volume,_) in enumerate(books):
                        screen.selected[key]=index
                        for fine in (False,True):
                            export(screen,v,ventures,canvas,book_id+('-fine' if fine else ''),
                                   book_title+(' · Deluxe' if fine else ''),book_links(index,fine))
                    continue
                if key=='chancery':
                    links.append(['report','Read the report',list(rows[0])])
                count=len(screen.rows(v,ventures))
                if key=='market':
                    _,pages=market_ui.page(screen,count)
                    back,_,ahead=market_ui.pager_rects(screen)
                    step=market_ui.PAGE
                    if section=='wares':
                        links.append(['market-rates','Market Rates',list(market_ui.link_rect(screen))])
                else:
                    _,pages=screen.page(count)
                    back,_,ahead=screen.pager_rects()
                    step=port_ui.ROWS
                for n in range(pages):
                    screen.selected[screen.view]=n*step
                    pager=[]
                    if n:
                        pager.append([slug if n==1 else f'{slug}-{n}','Previous page',list(back)])
                    if n+1<pages:
                        pager.append([f'{slug}-{n+2}','Next page',list(ahead)])
                    export(screen,v,ventures,canvas,slug if not n else f'{slug}-{n+1}',
                           title if not n else f'{title} · {n+1}',links+pager)
                screen.selected[screen.view]=0
        # This is a throwaway voyage. Make the report available just for its detail view.
        screen.tab=list(titles).index('chancery')
        v=copy(v)
        v.hold=copy(v.hold)
        v.said=list(v.said)
        v.crowns=deepcopy(v.crowns)
        v.buy_report()
        export(screen,v,ventures,canvas,'report','Report',[['chancery','Close report',list(screen.layout()[3][0])]])
        if screen.report_pager:
            back,ahead=screen.report_pager
            views['report']['links'].append(['report-2','Next page',list(ahead)])
            screen.report_page=1
            export(screen,v,ventures,canvas,'report-2','Report · 2',
                   [['report','Previous page',list(back)],['chancery','Close report',list(screen.layout()[3][0])]])
    else:
        talk=helm.inn.conversation
        for n in range(len(talk.pages)):
            talk.index=n
            links=[['inn-crew','Common room',[1660,270,285,80]],
                   ['inn-back','Leave table',[815,1354,270,80]]]
            next_key=f'tale-{n+2}' if n+1<len(talk.pages) else 'inn-back'
            links.append([next_key,'Continue',[675,1210,234,84]])
            links.append([next_key,'Continue',[30,1355,262,80]])
            if n:
                prev='tale' if n==1 else f'tale-{n}'
                links.append([prev,'Previous',[907,1210,215,84]])
                links.append([prev,'Previous',[295,1355,190,80]])
            export(helm.inn,v,helm.ventures,canvas,'tale' if not n else f'tale-{n+1}',
                   f'{talk.current.title} · {n+1}',links)
        (dest/'views.js').write_text('const town = '+json.dumps(dict(tabs=tabs,views=views),ensure_ascii=False,indent=2)+';\n')


def capture_port(screen,canvas,v,ventures,cursor):
    helm.ventures=ventures
    helm.port(screen,canvas,v,ventures,cursor)


class Visit(helm.Shots):
    def frame(self,v,events):
        if self.count==141:
            town(pg.display.get_surface(),v,'inn')
        return super().frame(v,events)


if __name__=='__main__':
    port_ui.PortScreen.draw=capture_port
    market_ui.CARD=(246,234,205)
    market_ui.BAND=(231,206,159)
    helm.show=town
    main.main(seas.NARROW_SEAS,Visit())
