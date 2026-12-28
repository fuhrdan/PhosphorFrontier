#!/usr/bin/env python3
"""Original 1980s-style text-terminal expedition. No external assets."""
import argparse
import json
import os
import random
import shutil
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from terminal import Terminal, PALETTES
from graphics import art, sprite, occupied, surface, bolt, MODES, landing_gear, wreck_frame, impact_frame
from service import UPGRADES, UPGRADE_KEYS, START_SALVAGE, panel
from exploration import prepare_secrets, open_secret, chart, CACHE_SALVAGE, meters
from terrain import build, FIXED, LENGTH, ROUTE_REVISION, ENTRANCE_END, ENTRANCE_FLOOR_END, FIRST_SHELF_START, FIRST_SHELF_END, METERS_PER_COLUMN, START_X, FORKS, UPPER_MAX, LOWER_MIN, branch_seed, FORK_SHARED, FORK_MERGE, FORK_TRANSITION

W, H = 80, 24
TICK = .095 / .8  # 20% fewer game ticks per second than v0.5.0
DEFAULT_SPEED = 100
MIN_SPEED = 1
MAX_SPEED = 400
SAVE = Path(__file__).with_name("FRONTIER.DAT")
SPRITES = art()
SHIP = SPRITES["ship"]
SHIP_HALF = len(SHIP[0])//2
SHIP_HEIGHT = len(SHIP)
LAND_HEIGHT = SHIP_HEIGHT+1
GROUNDED = {"gun"}
CEILING = {"crawler","rest_bat"}
DIRS={"7":(-1,-1),"8":(0,-1),"9":(1,-1),
      "4":(-1,0),"5":(0,0),"6":(1,0),
      "1":(-1,1),"2":(0,1),"3":(1,1),
      "up":(0,-1),"down":(0,1),"left":(-1,0),"right":(1,0)}
GUNS={"w":(1,-1),"s":(1,1),"d":(1,0),"a":(-1,0)}
CHART_KEYS={"tab","v"}
SHOOT_PERIOD={"gun":42,"sentinel":22,"cruiser":65}
AQUATIC={"fish","eel","turtle","cutter","cruiser"}

def clip(n,lo,hi): return max(lo,min(hi,n))

def speed_percent(value):
    """Argparse type: accept only whole-number percentages from 1 to 400."""
    try:
        percent=int(value)
    except (TypeError,ValueError):
        raise argparse.ArgumentTypeError("speed must be a whole number from 1 to 400") from None
    if not MIN_SPEED<=percent<=MAX_SPEED:
        raise argparse.ArgumentTypeError("speed must be a whole number from 1 to 400")
    return percent

def tick_interval(percent=DEFAULT_SPEED):
    """Wall-clock interval; one simulation tick always has the same physics."""
    return TICK * DEFAULT_SPEED / percent

def wait_for_tick(term,game,deadline):
    """Collect input while waiting, without advancing the simulation.

    At 1% speed a game tick lasts almost 12 seconds, so polling separately
    keeps quit, pause, chart navigation and idle screens responsive.
    """
    pending=[]
    while True:
        pending.extend(term.keys())
        idle=game.map_open or game.pause or game.finished or (game.combat_drill and not game.drill_started)
        if pending and (idle or any(k in CHART_KEYS or k in ("q","esc","p") for k in pending)):
            return pending
        remaining=deadline-time.monotonic()
        if remaining<=0:return pending
        time.sleep(min(.025,remaining))

@dataclass
class Enemy:
    x: int
    y: int
    kind: str
    hp: int
    born: int
    phase: int=0
    alive: bool=True
    spider_state: str="hanging"
    thread_top: int=-1
    state_ticks: int=0
    flee_ticks: int=0
    habitat: tuple=()
    patrol_dir: int=-1

@dataclass
class Bolt:
    x: int
    y: int
    dx: int
    dy: int
    enemy: bool=False
    ttl: int=90
    curve: int=0
    travel: int=0
    trail: list=field(default_factory=list)

    def advance(self):
        # Curved player pulses leave the nose horizontally, then climb/dive
        # at an increasing rate. Integer cell steps avoid collision skips.
        if self.curve:
            if self.travel:
                self.trail=(self.trail+[(self.x,self.y)])[-4:]
            self.travel+=1
            n=self.travel
            self.dy=self.curve if n>8 or (n>4 and n%2==1) else 0
        self.x+=self.dx
        self.y+=self.dy

@dataclass
class Wreck:
    x: int
    y: int
    age: int=0

    def cells(self,mode):
        row=wreck_frame(mode,self.age)
        return {(self.x+i-len(row)//2,self.y) for i,ch in enumerate(row) if ch!=" "}

@dataclass
class Impact:
    x: int
    y: int
    age: int=0

class Route:
    def __init__(self,seed,choices=(),opened=(),*,legacy_entrance=False):
        self.seed=seed
        self.choices=tuple(choices)
        self.top,self.bottom,self.fixed,self.shelves,self.narrow_zones,self.islands,self.water=build(seed,self.choices,legacy_entrance=legacy_entrance)
        self.secret_sites=prepare_secrets(seed,self.choices,self.top,self.bottom)
        self.opened=set()
        rng=random.Random(seed)
        self.enemies=[]
        placements=[(54,"float"),(61,"bat"),(66,"turtle"),(79,"rest_bat"),(88,"crawler"),
                    (100,"fish"),(128,"eel"),(156,"rest_bat"),(178,"gun"),(207,"cutter"),
                    (557,"bat"),(580,"fish"),(610,"crawler"),(650,"gun"),(700,"float"),
                    (1135,"float"),(1198,"eel"),(1238,"crawler"),(1255,"gun"),
                    (1578,"gun"),(1630,"cutter"),(1692,"bat")]
        for (_,a,_),(b,_,_) in zip(FIXED,FIXED[1:]):
            x=a+rng.randint(25,55)
            while x<b-20:
                placements.append((x,rng.choice(("float","gun","cutter","eel","crawler","bat","rest_bat","fish","turtle"))))
                x+=rng.randint(36,67)
        self.habitats={}
        # The opening retains its original population. Each chosen suffix
        # develops a distinct, deterministic population of its own.
        for j,c in enumerate(self.choices):
            f=FORKS[j]
            end=FORKS[j+1]-36 if j+1<len(FORKS) else LENGTH-45
            placements=[(x,k) for x,k in placements if not f-36<=x<end]
            rr=random.Random(branch_seed(seed,self.choices[:j+1]) ^ 0xA483)
            if c=="U":
                # Roost and ambush spider, plus a varied aerial population.
                placements.extend(((f+132,"rest_bat"),(f+158,"crawler"),(f+190,"bat")))
                x=f+211
                while x<end-12:
                    placements.append((x,rr.choice(("bat","crawler","rest_bat","float","cutter","gun"))))
                    x+=rr.randint(29,51)
            else:
                # Spread the hostile fauna across the dive and the deep tunnel.
                # Each patrol has its own territory rather than one small pond.
                entries=[(f+82,"turtle",f+70,f+97),
                         (f+137,"fish",f+124,f+158),
                         (f+161,"eel",f+151,f+177),
                         (f+185,"cruiser",f+175,f+204),
                         (f+218,"cutter",f+208,f+234)]
                for ex,k,lo,hi in entries:
                    hi=min(hi,end-8 if j+1==len(self.choices) and j+1==len(FORKS) else end-25)
                    if ex+3<=hi and ex>=lo+3 and all(v in self.water for v in range(lo,hi+1)):
                        placements.append((ex,k))
                        self.habitats[(ex,k)]=(lo,hi,-1)
        # Leave the branch choice safe; the underwater entry turtle is the
        # only exception to the normal post-fork population boundary.
        for i,(x,k) in enumerate(sorted(placements)):
            habitat=self.habitats.get((x,k),())
            if not habitat and any(f-40<=x<=f+122 for f in FORKS):continue
            width=len(SPRITES[k][0])//2
            if k in GROUNDED or k in CEILING:
                edge=self.bottom if k in GROUNDED else self.top
                candidates=[j for j in range(max(width,x-12),min(LENGTH-width-2,x+13)) if not any(f-40<=j<=f+122 for f in FORKS) and 0<=edge[j]<H and len(set(edge[j-width:j+width+2]))==1]
                if candidates:x=min(candidates,key=lambda j:abs(j-x))
                elif k in GROUNDED:k="bat"
                # Spiders and roosting bats can hang beneath sloping ceilings.
            y=(self.bottom[x]-len(SPRITES[k]) if k in GROUNDED else self.top[x]+1 if k in CEILING
               else (self.top[x]+self.bottom[x]-len(SPRITES[k]))//2)
            if k in CEILING:
                y=max(self.top[max(0,x-width):min(LENGTH,x+width+2)])+1
            habitat=self.habitats.get((x,k),())
            if habitat:y=max(y,self.water.get(x,-1)+1)
            self.enemies.append(Enemy(x,y,k,2 if k in ("gun","eel","crawler","turtle","cruiser") else 1,x,i*7,habitat=habitat))
        x=LENGTH-20
        self.enemies.append(Enemy(x,10,"sentinel",8,x,15))
        for key in opened:self.unlock(key)

    def unlock(self,key):
        if key not in self.secret_sites or key in self.opened:return False
        site=self.secret_sites[key]
        open_secret(site,self.top,self.bottom,self.islands)
        self.opened.add(key)
        return True

    def crack_at(self,x,y):
        for key,site in self.secret_sites.items():
            if key in self.opened or not site.crack_left<=x<=site.crack_right:continue
            edge=self.top if site.upper else self.bottom
            if min(edge[x],edge[x+1])-1<=y<=max(edge[x],edge[x+1])+1:
                return key
        return None

    def clear(self,x,y):
        if not (0<=x<LENGTH and 0<=y<H):return False
        xx=min(x+1,LENGTH-1)
        if not max(self.top[x],self.top[xx])<y<min(self.bottom[x],self.bottom[xx]):return False
        return not any(a<=y<=b for v in (x,xx) if v in self.islands for a,b in (self.islands[v],))

    def fit(self,x,y):
        return all(self.clear(v,r) for v in range(x-SHIP_HALF,x+SHIP_HALF+1) for r in range(y,y+SHIP_HEIGHT))

    def landing_edge(self,x):
        # In an opened lower bypass the top of the separating ridge remains
        # the main corridor's original landing surface.
        for site in self.secret_sites.values():
            if not site.upper and site.ridge_start<=x<=site.ridge_end and site.key in self.opened:
                if x in self.islands:return self.islands[x][0]
        return self.bottom[x]

    def flat(self,x):
        # Never place beacons on surfaces that move when a seal is opened.
        if not SHIP_HALF+1<=x<LENGTH-SHIP_HALF-1:return False
        if any(f-36<=x<=f+FORK_TRANSITION for f in FORKS):return False
        for site in self.secret_sites.values():
            if not site.upper and site.mouth-3<=x<=site.exit+3 and not site.ridge_start+3<=x<=site.ridge_end-3:
                return False
        edge=self.landing_edge(x)
        return (edge<H and len({self.landing_edge(v) for v in range(x-1,x+3)})==1
                and self.fit(x,edge-LAND_HEIGHT)
                and self.gear_clear(x,edge-LAND_HEIGHT))

    def gear_clear(self,x,y):
        return all(self.clear(v,y+SHIP_HEIGHT) for v in (x-1,x+1))

    def landing_y(self,x):
        return self.landing_edge(x)-LAND_HEIGHT

    def safe(self,x,y):
        candidates=[r for r in range(H-SHIP_HEIGHT+1) if self.fit(x,r)]
        return min(candidates,key=lambda r:abs(r-y)) if candidates else y

    def waterline(self,x):
        if x in self.water:return self.water[x]
        return None

    def immersed(self,x,y):
        level=self.waterline(x)
        return level is not None and y>=level

    def biome(self,x):
        for i in range(len(self.choices)-1,-1,-1):
            if x>=FORKS[i]:
                return "ROOSTS" if self.choices[i]=="U" else "UNDERWATER"
        return "APPROACH"

    def edge(self,x,upper=False,mode="unicode"):
        ys=self.top if upper else self.bottom
        return surface(mode,ys[x],ys[min(x+1,LENGTH-1)])

class Game:
    def __init__(self,seed=1,assist=False,checkpoint=None,graphics="unicode",auto_menu=False):
        self.choices=list(checkpoint.get("choices",[])) if checkpoint else []
        self.route=Route(seed,self.choices,checkpoint.get("opened_secrets",[]) if checkpoint else ())
        self.surveyed=checkpoint.get("surveyed",checkpoint["mile"]+checkpoint["x"]) if checkpoint else START_X
        self.stations=set(checkpoint.get("stations",[checkpoint["mile"]+checkpoint["x"]])) if checkpoint else set()
        self.collected_secrets=set(checkpoint.get("collected_secrets",[])) if checkpoint else set()
        self.sighted_secrets=set(checkpoint.get("sighted_secrets",[])) if checkpoint else set()
        self.map_open=False
        self.chart_index=0
        self.chart_page="overview"
        self.chart_sector=0
        self.chart_message=""
        self.notice=""
        self.notice_ticks=0
        self.graphics=graphics
        self.art=art(graphics)
        self.seed=seed
        self.assist=assist
        self.mile=0
        self.x=15
        self.y=self.route.safe(self.wx,11)
        self.dx,self.dy=0,0
        self.tick=0
        self.upgrades=set(checkpoint.get("upgrades",[])) if checkpoint else set()
        self.salvage=checkpoint.get("salvage",START_SALVAGE) if checkpoint else START_SALVAGE
        self.service_bands=set(checkpoint.get("service_bands",[])) if checkpoint else set()
        self.claimed=set(checkpoint.get("claimed",[])) if checkpoint else set()
        self.hull=self.max_hull
        self.auto_menu=auto_menu
        self.menu_open=False
        self.service_message=""
        self.landed=False
        self.gear=False
        self.repaired=False
        self.repair=0
        self.cooldown=0
        self.shots=[]
        self.wrecks=[]
        self.impacts=[]
        self.next_fire=0
        self.pause=False
        self.finished=False
        self.win=False
        self.reason=""
        self.quit=False
        self.new_checkpoint=None
        self.practice=False
        self.combat_drill=False
        self.drill_started=False
        if checkpoint:
            self.mile=clip(int(checkpoint["mile"]),0,LENGTH-W)
            self.x=clip(int(checkpoint["x"]),7,60)
            self.y=self.route.safe(self.wx,int(checkpoint["y"]))
            if self.route.flat(self.wx):
                self.y=self.route.landing_y(self.wx)
                self.landed=True
                self.gear=True
                self.repaired=True
                self.menu_open=self.auto_menu
            for en in self.route.enemies:
                if en.born<self.mile or self.enemy_id(en) in self.claimed: en.alive=False

    @property
    def wx(self): return self.mile+self.x

    @property
    def max_hull(self):return 3 if "hull" in self.upgrades else 2

    @property
    def submerged(self):return self.route.immersed(self.wx,self.y)

    def enemy_id(self,e):return f"{e.born}:{e.phase}"

    def checkpoint(self):
        if not self.landed or not self.repaired:return
        self.new_checkpoint={"route_revision":ROUTE_REVISION,"seed":self.seed,
            "mile":self.mile,"x":self.x,"y":self.y,"choices":list(self.choices),
            "salvage":self.salvage,"upgrades":sorted(self.upgrades),
            "service_bands":sorted(self.service_bands),"claimed":sorted(self.claimed),
            "surveyed":self.surveyed,"stations":sorted(self.stations),
            "opened_secrets":sorted(self.route.opened),"collected_secrets":sorted(self.collected_secrets),
            "sighted_secrets":sorted(self.sighted_secrets)}

    def finish_service(self):
        if not self.landed:return
        self.hull=self.max_hull
        self.repaired=True
        self.record_survey()
        self.stations.add(self.wx)
        band=max(0,(self.wx-START_X)*METERS_PER_COLUMN)//500
        if band not in self.service_bands:
            self.service_bands.add(band);self.salvage+=1
            self.service_message="Hull restored. +1 salvage for servicing a new sector."
        else:self.service_message="Hull restored."
        self.checkpoint()

    def record_survey(self):
        self.surveyed=max(self.surveyed,self.wx)
        for key,site in self.route.secret_sites.items():
            sensor=48 if "scanner" in self.upgrades else 24
            if 0<=site.crack_left-self.wx<=sensor:
                self.sighted_secrets.add(key)

    def collect_cache(self):
        for key,site in self.route.secret_sites.items():
            if key in self.route.opened and key not in self.collected_secrets:
                if abs(self.wx-site.cache_x)<=SHIP_HALF and self.y==site.cache_y:
                    self.collected_secrets.add(key)
                    self.salvage+=CACHE_SALVAGE
                    self.notice=f"SECRET CACHE recovered! +{CACHE_SALVAGE} salvage"
                    self.notice_ticks=80

    def open_chart(self):
        self.map_open=True
        self.chart_page="overview"
        self.chart_sector=min(len(FORKS),max(0,(self.wx-START_X)//(FORKS[0]-START_X)))
        self.chart_message=""
        stations=sorted(self.stations)
        if stations:
            self.chart_index=min(range(len(stations)),key=lambda i:abs(stations[i]-self.wx))
        else:self.chart_index=0

    def revisit(self):
        if not self.landed or not self.repaired or not self.stations:
            self.chart_message="Revisit requires a fully serviced landing.";return False
        sites=sorted(self.stations)
        target=sites[min(self.chart_index,len(sites)-1)]
        if not self.route.flat(target):
            self.chart_message="Beacon is no longer a safe landing.";return False
        dead={self.enemy_id(e) for e in self.route.enemies if not e.alive}|self.claimed
        self.route=Route(self.seed,self.choices,self.route.opened)
        for e in self.route.enemies:
            if self.enemy_id(e) in dead:e.alive=False
        self.mile=clip(target-START_X,0,LENGTH-W)
        self.x=target-self.mile
        self.y=self.route.landing_y(target)
        self.dx=self.dy=0
        self.shots=[]
        self.wrecks=[]
        self.impacts=[]
        self.cooldown=0
        self.menu_open=False
        self.map_open=False
        self.service_message="Revisited charted beacon."
        self.checkpoint()
        return True

    def purchase(self,key):
        if not self.landed or not self.menu_open or key not in UPGRADES:return False
        item=UPGRADES[key]
        if item.key in self.upgrades:
            self.service_message=item.name+" already fitted.";return False
        if self.salvage<item.cost:
            self.service_message=f"Need {item.cost-self.salvage} more salvage.";return False
        self.salvage-=item.cost;self.upgrades.add(item.key)
        if item.key=="hull" and self.repaired:self.hull=self.max_hull
        elif item.key=="hull":self.hull+=1
        if self.repaired:self.checkpoint()
        self.service_message=item.name+" installed."
        return True

    def award_enemy(self,e):
        identity=self.enemy_id(e)
        if identity not in self.claimed:
            self.claimed.add(identity)
            self.salvage+=2 if e.kind in ("cruiser","gun","eel","crawler","turtle") else 1

    def craft(self):
        # One-row, five-cell literal scout; the rear cell shows damage.
        body=self.art["ship" if self.hull>1 else "damaged"]
        return body+(landing_gear(self.graphics),) if self.landed else body

    def damage(self,reason,fatal=False):
        if self.finished or self.assist: return
        if fatal:
            self.hull=0
        elif self.cooldown: return
        else:
            self.hull-=1
        if self.hull<=0:
            self.finished=True
            self.reason=reason
        else:
            if self.hull==1:self.dy=1
            self.cooldown=9
            self.repair=0

    def land(self):
        self.y=self.route.landing_y(self.wx)
        self.dx=self.dy=0
        self.landed=True
        self.gear=True
        self.repaired=False
        self.repair=0
        self.menu_open=self.auto_menu
        self.service_message=""
        self.record_survey()

    def fire(self,dx,dy):
        if (dx,dy) not in GUNS.values() or self.tick<self.next_fire or self.landed: return
        # W/S and D all leave the front of the craft at ship height.
        x=self.wx+(SHIP_HALF+1)*dx
        y=self.y
        self.next_fire=self.tick+(2 if "weapons" in self.upgrades else 3)
        if self.route.clear(x,y):
            self.shots.append(Bolt(x-dx,y,dx,0,curve=dy))
        else:
            self.terrain_impact(x,y,False)

    def terrain_impact(self,x,y,hostile):
        # Only a marked fissure opens. Ordinary rock remains intact.
        self.add_impact(x,y)
        if not hostile:
            key=self.route.crack_at(x,y)
            if key is not None and self.route.unlock(key):
                self.sighted_secrets.add(key)
                self.notice="SECRET PASSAGE OPEN - enter the hidden tunnel"
                self.notice_ticks=90

    def add_impact(self,x,y):
        if self.mile<=x<self.mile+W and 0<=y<H:
            self.impacts.append(Impact(x,y))

    def age_impacts(self):
        for effect in self.impacts:effect.age+=1
        self.impacts=[effect for effect in self.impacts if effect.age<8 and effect.x>=self.mile-2]

    def step(self,keys=()):
        if self.map_open:
            if "q" in keys:self.quit=True;return
            if any(k in CHART_KEYS or k=="esc" for k in keys):self.map_open=False;return
            for k in keys:
                if k=="l":
                    self.chart_page="terrain" if self.chart_page=="overview" else "overview"
                elif self.chart_page=="terrain":
                    last=min(len(FORKS),max(0,(self.surveyed-START_X)//(FORKS[0]-START_X)))
                    if k=="left":self.chart_sector=max(0,self.chart_sector-1)
                    elif k=="right":self.chart_sector=min(last,self.chart_sector+1)
                elif k in ("up","k"):self.chart_index=max(0,self.chart_index-1)
                elif k in ("down","j"):self.chart_index=min(max(0,len(self.stations)-1),self.chart_index+1)
                elif k=="enter":self.revisit();return
            return
        if any(k in CHART_KEYS for k in keys):
            self.record_survey();self.open_chart();return
        # Landed service controls are separate from flight movement keys.
        for k in keys:
            if k=="esc" and self.menu_open:
                self.menu_open=False
                return
            if k in ("esc","q"):
                self.quit=True
                return
            if k=="p" and not self.menu_open:self.pause=not self.pause
        if self.pause or self.finished:return
        if self.combat_drill and not self.drill_started:
            if not any(k in GUNS or k in DIRS for k in keys):return
            self.drill_started=True
        self.tick+=1
        self.notice_ticks=max(0,self.notice_ticks-1)
        self.cooldown=max(0,self.cooldown-1)
        if self.landed:
            for k in keys:
                if k=="m":self.menu_open=not self.menu_open
                elif self.menu_open and k in UPGRADES:self.purchase(k)
                elif self.menu_open and k=="r":self.finish_service()
                elif k=="t" and self.repaired and not self.menu_open:
                    self.landed=False
                    self.gear=False
                    self.y=max(self.route.top[self.wx]+1,self.y-1)
                    self.dx,self.dy=0,-1
                    break
            if self.landed:
                if not self.repaired:
                    self.repair+=1
                    if self.repair>=(8 if "gear" in self.upgrades else 15):
                        self.finish_service()
                return
        else:
            self.age_impacts()
            for k in keys:
                if k in DIRS:
                    self.dx,self.dy=DIRS[k]
                elif k in GUNS:self.fire(*GUNS[k])
        # Stop at the exact fork gate only if the pilot has not aligned with
        # a lane. Vertical steering remains active; no menu or teleport.
        gate=FORKS[len(self.choices)] if len(self.choices)<len(FORKS) else None
        drag=self.submerged and "drive" not in self.upgrades and self.tick%5==0
        if not self.combat_drill and self.mile<LENGTH-W and (gate is None or self.wx<gate) and not drag:
            self.mile+=1
        if self.tick%2==0:
            self.x=clip(self.x+self.dx,7,60)
            if gate is not None and self.wx>gate:
                self.x=gate-self.mile
            dy=1 if self.hull==1 else self.dy
            # If damaged, descent cannot be cancelled but horizontal steering
            # stays responsive; choose a suitable flat surface below.
            # The open approach has screen limits, not invisible terrain.
            ny=clip(self.y+dy,0,H-SHIP_HEIGHT)
            if dy>0 and self.route.flat(self.wx) and ny>=self.route.landing_y(self.wx) and self.y<=self.route.landing_y(self.wx):
                self.land()
                return
            self.y=ny
        self.gear=False
        if gate is not None and self.wx>=gate:
            if self.y<=UPPER_MAX:
                self.select_branch("U")
            elif self.y>=LOWER_MIN:
                self.select_branch("D")
        if not self.route.fit(self.wx,self.y):
            if self.assist:
                self.y=self.route.safe(self.wx,self.y)
                self.dy=0
            else:
                self.damage("You struck the terrain.",fatal=True)
                return
        self.record_survey()
        self.collect_cache()
        self.advance_enemies()
        self.advance_bolts()
        self.advance_wrecks()

    def select_branch(self,choice):
        gate=FORKS[len(self.choices)]
        self.choices.append(choice)
        old=self.route
        self.route=Route(self.seed,self.choices,old.opened)
        # Preserve all previously encountered enemies and their state.
        self.route.enemies=[e for e in old.enemies if e.born<gate-36]+[e for e in self.route.enemies if e.born>=gate-36]
        self.shots=[b for b in self.shots if b.x<gate or self.route.clear(b.x,b.y)]
        self.wrecks=[w for w in self.wrecks if all(self.route.clear(x,y) for x,y in w.cells(self.graphics))]

    def enemy_cells(self,e):
        return {(e.x+dx,e.y+dy) for dx,dy in occupied(e.kind,self.graphics,0 if e.kind=="crawler" and e.spider_state=="hanging" else self.tick,0 if e.kind=="crawler" and e.spider_state=="hanging" else e.phase)}

    def ship_cells(self):
        return {(self.wx+i-len(row)//2,self.y+j) for j,row in enumerate(self.craft())
                for i,ch in enumerate(row) if ch!=" "}

    def enemy_frame(self,e):
        return sprite(e.kind,self.graphics,0,0) if e.kind=="crawler" and e.spider_state=="hanging" else sprite(e.kind,self.graphics,self.tick,e.phase)

    def advance_enemies(self):
        for e in self.route.enemies:
            if not e.alive or e.born>self.mile+W or e.x<self.mile-7:continue
            # Nearby shots startle bats. No extra hostile projectiles.
            startled=any(not b.enemy and abs(b.x-e.x)<=9 and abs(b.y-e.y)<=4 for b in self.shots)
            if e.kind=="rest_bat" and (abs(e.x-self.wx)<17 or startled):
                e.kind="bat";e.y=max(self.route.top[e.x]+1,e.y-1)
            if e.kind=="bat" and startled:e.flee_ticks=15
            if e.flee_ticks:e.flee_ticks-=1
            if e.kind=="float" and self.tick%6==0:
                e.x-=1
                e.y+=1 if (self.tick//21+e.phase)%2==0 else -1
            elif e.kind=="bat" and e.flee_ticks and self.tick%3==0:
                e.x+=1 if e.x>=self.wx else -1
                e.y-=1
            elif e.habitat and e.kind in AQUATIC:
                cadence=7 if e.kind=="turtle" else 5 if e.kind in ("eel","cruiser") else 3
                if self.tick%cadence==0:
                    lo,hi,_=e.habitat
                    if e.x<=lo+3 or e.x>=hi-3:
                        e.patrol_dir=1 if e.x<=lo+3 else -1
                    if e.kind in ("fish","cutter") and self.submerged and abs(e.x-self.wx)<19:
                        e.patrol_dir=1 if self.wx>e.x else -1
                        e.y+=(self.y>e.y)-(self.y<e.y)
                    else:
                        e.y+=1 if (self.tick//24+e.phase)%2==0 else -1
                    e.x=clip(e.x+e.patrol_dir,lo+3,hi-3)
            elif e.kind in ("cutter","bat") and self.tick%4==0 and not e.flee_ticks:
                e.x-=2 if e.kind=="cutter" else 1
                e.y+=(self.y>e.y)-(self.y<e.y)
            elif e.kind in ("eel","fish","turtle") and self.tick%5==0:
                e.x-=1
                e.y+=1 if (self.tick//30+e.phase)%2==0 else -1
            elif e.kind=="sentinel" and self.tick%12==0:
                e.y=clip(e.y+(1 if self.tick//80%2==0 else -1),5,16)
            if not 0<=e.x<LENGTH:e.alive=False;continue
            rows=self.enemy_frame(e)
            span=range(max(0,e.x-len(rows[0])//2),min(LENGTH,e.x+(len(rows[0])+1)//2+1))
            high=max(self.route.top[v] for v in span)+1
            low=min(self.route.bottom[v] for v in span)-len(rows)
            if e.kind in GROUNDED:e.y=low
            elif e.kind=="rest_bat":e.y=high
            elif e.kind=="crawler":
                e.state_ticks+=1
                ahead=e.x-self.wx
                if e.spider_state=="hanging":
                    e.y=high
                    if 0<=ahead<=22:
                        e.spider_state="warning";e.state_ticks=0
                        e.thread_top=self.route.top[e.x]
                elif e.spider_state=="warning":
                    e.y=high
                    if e.state_ticks>=4:
                        e.spider_state="dropping";e.state_ticks=0
                elif e.spider_state=="dropping":
                    if e.state_ticks%2==0:e.y=min(low,e.y+1)
                    if ahead<-10 or ahead>30:
                        e.spider_state="climbing";e.state_ticks=0
                    elif e.y>=low:
                        e.spider_state="waiting";e.state_ticks=0
                elif e.spider_state=="waiting":
                    e.y=low
                    if e.state_ticks>=10 and (ahead<-12 or ahead>30):
                        e.spider_state="climbing";e.state_ticks=0
                elif e.spider_state=="climbing":
                    if e.state_ticks%2==0:e.y=max(high,e.y-1)
                    if e.y<=high:
                        e.spider_state="hanging";e.thread_top=-1;e.state_ticks=0
                e.y=clip(e.y,high,low)
            else:
                if e.habitat:high=max(high,max(self.route.water.get(v,-1) for v in span)+1)
                e.y=clip(e.y,high,low)
            # Enemies may not collide or shoot through a rock divider.
            if not all(self.route.clear(x,y) for x,y in self.enemy_cells(e)):
                continue
            if self.enemy_cells(e)&self.ship_cells():
                self.damage("Your craft collided with a hostile object.")
                if e.kind!="sentinel":e.alive=False
            # Only armed sentries, sea cruisers and the final sentinel shoot. Creatures
            # threaten the scout through movement and physical contact.
            period=SHOOT_PERIOD.get(e.kind,0)
            if e.alive and period and (e.kind!="cruiser" or self.submerged) and (self.tick+e.phase)%period==0 and self.wx<e.x<self.mile+W:
                y=e.y if e.kind=="gun" else e.y+len(rows)//2
                dx,dy=(-1,0)
                if e.kind=="gun" and self.y<e.y:dx,dy=(-1,-1)
                self.shots.append(Bolt(e.x-len(rows[0])//2,y,dx,dy,True))

    def advance_bolts(self):
        live=[]
        for b in self.shots:
            b.ttl-=1
            hit=False
            # Submerged curved rounds still visibly progress ahead of a
            # scrolling craft, but have occasional slower ticks without the
            # pulse stabilizer. Horizontal and hostile bolt speeds are unchanged.
            dry_or_upgraded="weapons" in self.upgrades or not self.route.immersed(b.x,b.y)
            speed=2 if b.dx and not b.enemy and (dry_or_upgraded or (b.curve and self.tick%3!=0)) else 1
            for _ in range(speed):
                b.advance()
                if not self.mile<=b.x<self.mile+W:
                    hit=True;break
                if not self.route.clear(b.x,b.y):
                    self.terrain_impact(b.x,b.y,b.enemy)
                    hit=True;break
                if b.enemy:
                    if (b.x,b.y) in self.ship_cells():
                        self.damage("Your craft was hit by enemy fire.")
                        hit=True;break
                else:
                    # A second hit shatters the wreck, not the already-dead
                    # enemy. No second salvage reward can be earned.
                    wreck=next((w for w in self.wrecks if (b.x,b.y) in w.cells(self.graphics)),None)
                    if wreck is not None:
                        self.wrecks.remove(wreck)
                        self.add_impact(b.x,b.y)
                        hit=True;break
                    for e in self.route.enemies:
                        if e.alive and abs(e.x-b.x)<=len(SPRITES[e.kind][0])//2 and e.y<=b.y<e.y+len(SPRITES[e.kind]) and (b.x,b.y) in self.enemy_cells(e):
                            e.hp-=1;hit=True
                            if e.hp<=0:
                                e.alive=False
                                self.award_enemy(e)
                                self.add_impact(b.x,b.y)
                                if e.kind=="sentinel":
                                    self.finished=self.win=True
                                    self.reason="The expedition is complete."
                                else:
                                    self.wrecks.append(Wreck(e.x,e.y))
                            break
                    if hit:break
            if not hit and b.ttl>0:live.append(b)
        self.shots=live

    def advance_wrecks(self):
        # Debris is a physical hazard, independent of the harmless flash.
        # It falls through air and sinks more slowly in water.
        survivors=[]
        for wreck in self.wrecks:
            if wreck.x<self.mile-2 or wreck.x>=self.mile+W+2:continue
            wreck.age+=1
            cadence=3 if self.route.immersed(wreck.x,wreck.y) else 2
            # Check the current cells before moving to prevent phase skips.
            if wreck.cells(self.graphics)&self.ship_cells():
                self.damage("Falling wreckage destroyed your craft.",fatal=True)
                self.add_impact(wreck.x,wreck.y)
                continue
            if wreck.age%cadence==0:wreck.y+=1
            blocked=next(((x,y) for x,y in sorted(wreck.cells(self.graphics)) if not self.route.clear(x,y)),None)
            if blocked is not None:
                self.add_impact(*blocked)
                continue
            if wreck.cells(self.graphics)&self.ship_cells():
                self.damage("Falling wreckage destroyed your craft.",fatal=True)
                self.add_impact(wreck.x,wreck.y)
                continue
            survivors.append(wreck)
        self.wrecks=survivors

    def render(self):
        if self.map_open:return chart(self)
        if self.menu_open and self.landed:return panel(self)
        # Like a character terminal: individual outline cells, not a filled
        # tile world. Every frame is exactly 80 columns by 25 rows.
        grid=[[" "]*W for _ in range(H)]
        def paint(x,y,text):
            if 0<=y<H:
                for j,c in enumerate(text):
                    if 0<=x+j<W and c!=" ":grid[y][x+j]=c
        for sx in range(W):
            x=self.mile+sx
            for upper in (True,False):
                y,glyph=self.route.edge(x,upper,self.graphics)
                if 0<=y<H: grid[y][sx]=glyph
        # Rock is outlined with the same angular contour art as the walls.
        for x,(a,b) in self.route.islands.items():
            sx=x-self.mile
            if 0<=sx<W:
                na,nb=self.route.islands.get(x+1,(a,b))
                for y in range(a+1,b):
                    if self.route.top[x]<y<self.route.bottom[x]:
                        paint(sx,y,"#" if self.graphics=="ascii" else "░")
                for y,next_y in ((a,na),(b,nb)):
                    row,ch=surface(self.graphics,y,next_y)
                    if self.route.top[x]<row<self.route.bottom[x]:
                        paint(sx,row,ch)
        # Show the dive mouth even before selecting the lower branch.
        # Fully flooded columns have a submerged ceiling, not a surface line.
        for sx in range(W):
            x=self.mile+sx
            level=self.route.waterline(x)
            if level is None and any(f+4<=x<f+FORK_SHARED for f in FORKS):
                level=15
            if level is not None:
                if 0<=level<H and x%3!=2 and self.route.clear(x,level):
                    paint(sx,level,"~")
                # Sparse animated bubbles mark water even when the surface
                # is above the viewport. They never affect collisions.
                if x%11==0:
                    yy=self.route.bottom[x]-2-((self.tick//3+x//11)%7)
                    if yy>level and self.route.clear(x,yy):
                        paint(sx,yy,"." if self.graphics=="ascii" else "·")
        for key,site in self.route.secret_sites.items():
            if key not in self.route.opened:
                edge=self.route.top if site.upper else self.route.bottom
                for x in range(site.crack_left,site.crack_right+1):
                    if x%2==0:
                        paint(x-self.mile,min(edge[x],edge[x+1]),":")
            elif key not in self.collected_secrets:
                paint(site.cache_x-self.mile,site.cache_y,"$")
        for e in self.route.enemies:
            if e.alive and all(self.route.clear(x,y) for x,y in self.enemy_cells(e)):
                if e.kind=="crawler" and e.thread_top>=0:
                    for y in range(e.thread_top+1,e.y):
                        if self.route.clear(e.x,y):paint(e.x-self.mile,y,"|" if self.graphics=="ascii" else "│")
                for j,r in enumerate(self.enemy_frame(e)):
                    paint(e.x-self.mile-len(r)//2,e.y+j,r)
        for impact in self.impacts:
            rows=impact_frame(self.graphics,impact.age)
            for j,row in enumerate(rows):
                y=impact.y+j-len(rows)//2
                for i,ch in enumerate(row):
                    x=impact.x+i-len(row)//2
                    if ch!=" " and ((x,y)==(impact.x,impact.y) or self.route.clear(x,y)):
                        paint(x-self.mile,y,ch)
        for wreck in self.wrecks:
            row=wreck_frame(self.graphics,wreck.age)
            paint(wreck.x-self.mile-len(row)//2,wreck.y,row)
        # A brief non-colliding trace makes the changing tangent of W/S
        # visible even at the terminal's low character-cell refresh rate.
        for b in self.shots:
            for x,y in b.trail:
                sx=x-self.mile
                if 0<=sx<W and self.route.clear(x,y) and grid[y][sx]==" ":
                    paint(sx,y,"." if self.graphics=="ascii" else "·")
        for b in self.shots:
            paint(b.x-self.mile,b.y,bolt(self.graphics,b.enemy,b.dx,b.dy))
        for j,r in enumerate(self.craft()):
            paint(self.x-SHIP_HALF,self.y+j,r)
        meters=max(0,(self.wx-START_X)*METERS_PER_COLUMN)
        trail="".join(self.choices) or "-"
        nxt=(len(self.choices)+1)*1500
        hull=f"{self.hull}/{self.max_hull}"
        environment="SUBMERGED" if self.submerged else self.route.biome(self.wx)
        # Keep the lower branch readable even during a full dive.
        status=f"{meters:5d}m Hull:{hull} Salv:{self.salvage} {environment} Route:{trail}"
        if len(self.choices)<len(FORKS):
            status+=f" Fork:{nxt}m"
            if 0<=nxt-meters<=225:
                status=f"{meters:5d}m {'DIVE ' if self.submerged else ''}SPLIT {nxt}m: UP / DOWN, 5 level Route:{trail}"
        if self.submerged and (len(self.choices)==len(FORKS) or nxt-meters>225):
            status+=" DRIVE+" if "drive" in self.upgrades else " DRAG"
        if self.hull==1 and not self.landed:status=f"{meters:5d}m DAMAGED - LAND QUICKLY  {environment} Route:{trail}"
        if "scanner" in self.upgrades and not self.landed:
            next_ledge=next((x for x in range(self.wx,min(LENGTH,self.wx+180)) if self.route.flat(x)),None)
            indicator=f" Ledge:{(next_ledge-self.wx)*METERS_PER_COLUMN}m" if next_ledge is not None else " Ledge:--"
            status=status[:73-len(indicator)-(11 if self.practice else 0)].rstrip()+indicator
        if self.landed:
            flag="SUBMERGED " if self.submerged else ""
            status=f"{meters:5d}m {flag}{'Ready' if self.repaired else 'Repairing'}  Hull:{hull}  Salv:{self.salvage}  M:Service"
            if self.repaired:status+="  T:Take off"
        if not self.landed and self.hull>1:
            nearby=next((site for key,site in self.route.secret_sites.items() if key not in self.route.opened and 0<=site.crack_right-self.wx and site.crack_left-self.wx<=(48 if "scanner" in self.upgrades else 24)),None)
            if self.notice_ticks:status=f"{meters:5d}m {environment} {self.notice}  Salv:{self.salvage}"
            elif nearby:
                status=f"{meters:5d}m {environment} FISSURE {'ABOVE' if nearby.upper else 'BELOW'} - shoot {nearby.shot}  Salv:{self.salvage}"
        if self.practice and not self.landed:status="PRACTICE | "+status
        if self.combat_drill and not self.landed and not self.finished:
            status=f"DRILL WASD:fire  5:level  Wrecks:{len(self.wrecks)}  Hull:{hull}  CURVED"
            if not self.drill_started:status="DRILL W:curve up S:curve down  A/D:straight  Q:Exit"
        status=status[:72].rstrip()+" TAB:Map"
        if self.pause:status="Paused. Press P to resume."
        if self.finished:status=self.reason+"  Press ENTER."
        return "\n".join(["".join(row) for row in grid]+[status[:80].ljust(80)])

def read_checkpoint():
    try:
        o=json.loads(SAVE.read_text(encoding="ascii"))
        if not isinstance(o,dict) or not all(type(o[k]) is int for k in ("seed","mile","x","y")):return None
        if not (0<=o["mile"]<=LENGTH-W and 7<=o["x"]<=60):return None
        x=o["mile"]+o["x"]
        rev=o.get("route_revision")
        # Older saves can migrate only before the first altered approach.
        if rev not in (ROUTE_REVISION,7,6,5,4) and not ((rev==3 and x<FORKS[0]-36) or (rev==2 and ENTRANCE_END<=x<FORKS[0]-36)):return None
        choices=o.get("choices",[])
        if not isinstance(choices,list) or any(c not in ("U","D") for c in choices):return None
        surveyed=o.get("surveyed",x)
        if type(surveyed) is not int or not x<=surveyed<LENGTH:return None
        if len(choices)!=sum(f<=surveyed for f in FORKS):return None
        if len(choices)<sum(f<=x for f in FORKS):return None
        stations=o.get("stations",[x])
        if not isinstance(stations,list) or len(stations)>LENGTH or any(type(v) is not int or not 7<=v<=LENGTH-W+60 or v>surveyed for v in stations):return None
        valid_keys={"".join(choices[:i+1]) for i in range(min(4,len(choices)))}
        opened=o.get("opened_secrets",[])
        collected=o.get("collected_secrets",[])
        sighted=o.get("sighted_secrets",[])
        for records in (opened,collected,sighted):
            if not isinstance(records,list) or any(not isinstance(k,str) or k not in valid_keys for k in records):return None
        if not set(collected)<=set(opened):return None
        upgrades=o.get("upgrades",[])
        salvage=o.get("salvage",START_SALVAGE)
        bands=o.get("service_bands",[])
        claimed=o.get("claimed",[])
        if not isinstance(upgrades,list) or any(not isinstance(k,str) or k not in UPGRADE_KEYS for k in upgrades):return None
        if type(salvage) is not int or not 0<=salvage<=100000:return None
        if not isinstance(bands,list) or any(type(v) is not int or not 0<=v<=20 for v in bands):return None
        if not isinstance(claimed,list) or len(claimed)>500 or any(not isinstance(v,str) or len(v)>32 for v in claimed):return None
        route=Route(o["seed"],choices,opened)
        # Only relocate a verified old landing affected by the entrance edit.
        # All later beacons and inventory stay intact. Never accept an
        # arbitrary invalid station or malformed saved y coordinate.
        if rev in (7,6,5,4):
            invalid=[v for v in stations if not route.flat(v)]
            landing_changed=not route.flat(x) or o["y"]!=route.landing_y(x)
            if invalid or landing_changed:
                old=Route(o["seed"],choices,opened,legacy_entrance=True)
                affected=lambda v: v<ENTRANCE_FLOOR_END+3 and old.flat(v)
                if any(not affected(v) for v in invalid):return None
                if landing_changed and (not affected(x) or o["y"]!=old.landing_y(x)):return None
                new_shelf=[v for v in range(FIRST_SHELF_START,FIRST_SHELF_END+1) if route.flat(v)]
                if not new_shelf:return None
                def replacement(v):
                    return min(new_shelf,key=lambda p:abs(p-v))
                stations=[replacement(v) if v in invalid else v for v in stations]
                if landing_changed:
                    x=replacement(x) if not route.flat(x) else x
                    o=dict(o,mile=x-START_X,x=START_X,y=route.landing_y(x))
                surveyed=max([surveyed,x]+stations)
        if any(not route.flat(v) for v in stations):return None
        if route.flat(x) and o["y"]==route.landing_y(x):
            return dict(o,route_revision=ROUTE_REVISION,choices=choices,upgrades=upgrades,salvage=salvage,service_bands=bands,claimed=claimed,
                        surveyed=surveyed,stations=sorted(set(stations)|{x}),opened_secrets=opened,collected_secrets=collected,sighted_secrets=sighted)
    except (OSError,ValueError,KeyError,TypeError):pass
    return None

def write_checkpoint(d):
    try:
        tmp=SAVE.with_suffix(".TMP")
        tmp.write_text(json.dumps(d,ensure_ascii=True),encoding="ascii")
        os.replace(tmp,SAVE)
    except OSError:pass

def centered(lines):
    rows=[""]*25
    for i,s in lines.items():rows[i]=s[:80].center(80)
    return "\n".join(s.ljust(80) for s in rows)

def intro(seed,checkpoint,graphics="unicode"):
    rows={4:"P H O S P H O R   F R O N T I E R",
          6:art(graphics)["ship"][0],
          
          8:"A journey through the forbidden deep.  v0.9.4",
          10:"7 8 9       Keypad sets the flight direction.",
          11:"4 5 6       5 levels out; arrows also work.",
          12:"1 2 3       W/S curve up/down; A/D fire left/right.",
          14:"Shoot falling wrecks again before they strike your craft.",
          16:"One hit damages your craft. Descend onto a flat ledge to repair.",
          17:"M opens service after landing; T takes off. P pauses; ESC exits.",
          18:"Every 1500m choose a tunnel. TAB/V opens the expedition chart.",
          20:"Press ENTER to begin the expedition.",
          23:f"Route seed: {seed}  |  N: new seed  |  Q: quit"}
    if checkpoint:
        rows[21]=f"Press R to resume the saved route ({''.join(checkpoint.get('choices',[])) or '-'})."
    return centered(rows)

def demo_keys(game):
    if game.map_open:return ["tab"]
    if game.landed:return ["m"] if game.menu_open else ["t"] if game.repaired else []
    if len(game.choices)<len(FORKS):
        gate=FORKS[len(game.choices)]
        if gate-game.wx<=24:
            target=6 if len(game.choices)%2==0 else 18
            return ["8" if game.y>target else "2" if game.y<target else "5","d"]
    for i,c in enumerate(game.choices):
        if 0<=game.wx-FORKS[i]<FORK_MERGE:
            target=6 if c=="U" else 18
            return ["8" if game.y>target else "2" if game.y<target else "5","d"]
    target=game.route.safe(min(LENGTH-SHIP_HALF-2,game.wx+3),game.y)
    if target==game.y:
        v=min(LENGTH-1,game.wx+4)
        target=(game.route.top[v]+game.route.bottom[v])//2
    boss=game.route.enemies[-1]
    if boss.x-game.wx<60:
        # Move toward the sentinel in the final chamber rather than fire
        # indefinitely into an intervening ridge from a fixed screen column.
        target=game.route.safe(game.wx,boss.y+1)
        if game.mile==LENGTH-W and game.x<48:
            return ["9" if game.y>target else "3" if game.y<target else "6","d"]
    target=game.route.safe(game.wx,target)
    return ["8" if game.y>target else "2" if game.y<target else "5","d"]

def practice_game(seed,number,choices=(),graphics="unicode",assist=False):
    """Begin 100m before the selected junction, without touching saved data."""
    g=Game(seed,assist,graphics=graphics)
    g.practice=True
    g.choices=list(choices)
    g.route=Route(seed,g.choices)
    g.mile=FORKS[number-1]-20-START_X
    g.y=g.route.safe(g.wx,11)
    g.route.enemies=[e for e in g.route.enemies if e.born>=g.mile]
    g.record_survey()
    return g

def service_practice(seed=42,graphics="unicode",assist=False,auto_menu=False):
    g=Game(seed,assist,graphics=graphics,auto_menu=auto_menu)
    g.practice=True
    g.mile=next(x for x in range(FIRST_SHELF_START,FIRST_SHELF_END+1) if g.route.flat(x))-g.x
    g.hull=1
    g.land()
    return g

def secret_practice(seed=42,side="U",graphics="unicode",assist=False):
    g=Game(seed,assist,graphics=graphics)
    g.practice=True
    g.choices=[side];g.route=Route(seed,g.choices)
    site=g.route.secret_sites[side]
    g.mile=site.crack_left-14-g.x
    g.y=g.route.safe(g.wx,17 if site.upper else 6)
    g.route.enemies=[e for e in g.route.enemies if e.born>=g.mile]
    g.record_survey()
    return g

def combat_practice(seed=42,graphics="unicode",assist=False):
    """A stationary practice chamber with real enemies and effects; no saves."""
    g=Game(seed,assist,graphics=graphics)
    g.practice=g.combat_drill=True
    g.x=30;g.y=11
    g.route.top=[1]*LENGTH;g.route.bottom=[22]*LENGTH
    g.route.islands={};g.route.water={}
    g.route.enemies=[
        Enemy(g.wx+10,g.y-3,"float",1,g.wx+10,0),
        Enemy(g.wx-11,g.y,"bat",1,g.wx-11,1),
        Enemy(g.wx+14,g.y,"float",1,g.wx+14,2),
        Enemy(g.wx+13,g.y+4,"turtle",1,g.wx+13,3),
    ]
    return g

def chart_preview(seed=42,graphics="unicode"):
    # A representative chart of an example expedition, not the user's save.
    g=Game(seed,graphics=graphics)
    g.practice=True
    g.choices=["U","D"];g.route=Route(seed,g.choices,["U"])
    g.collected_secrets={"U"};g.sighted_secrets={"U"};g.salvage=7
    g.stations={x for x in ((FIRST_SHELF_START+FIRST_SHELF_END)//2,FORKS[0]+107,FORKS[1]+107) if g.route.flat(x)}
    g.mile=FORKS[1]+107-g.x
    g.y=g.route.landing_y(g.wx);g.landed=g.repaired=g.gear=True
    g.record_survey();g.open_chart()
    return g

def main():
    p=argparse.ArgumentParser(description="Phosphor Frontier - classic character terminal build.")
    p.add_argument("--seed",type=int)
    p.add_argument("-speed","--speed",type=speed_percent,default=DEFAULT_SPEED,
                   metavar="PERCENT",help="game speed: 1-400 percent (default 100)")
    p.add_argument("--palette",choices=PALETTES,default="default")
    p.add_argument("--graphics",choices=MODES,default="unicode",help="unicode: stock geometric glyphs; cp437: DOS glyphs; ascii: 7-bit fallback")
    p.add_argument("--assist",action="store_true")
    p.add_argument("--demo",action="store_true")
    p.add_argument("--auto-menu",action="store_true",help="automatically show field service on touchdown")
    p.add_argument("--angled-fire",action="store_true",help=argparse.SUPPRESS)  # old launcher flag: curved fire is now default
    mode=p.add_mutually_exclusive_group()
    mode.add_argument("--snapshot",type=int,metavar="COLUMN",help="render a view at the given scroll column")
    mode.add_argument("--practice-fork",type=int,choices=range(1,len(FORKS)+1),metavar="N",help="start 100m before junction N (1-5), never writes saves")
    mode.add_argument("--practice-combat",action="store_true",help="stationary chamber for shots, impacts and wrecks (no saves)")
    mode.add_argument("--practice-shots",action="store_true",help="empty chamber to compare full curved trajectories (no saves)")
    mode.add_argument("--practice-service",action="store_true",help="start at a landing ledge (no save writes)")
    mode.add_argument("--practice-secret",type=str.upper,choices=("U","D"),help="practice a sealed side tunnel without save writes")
    mode.add_argument("--practice-chart",action="store_true",help="try the chart and beacon revisits with sample progress, without saves")
    mode.add_argument("--chart-preview",action="store_true",help="print a sample expedition chart")
    mode.add_argument("--terrain-preview",action="store_true",help="print a sample terrain survey")
    mode.add_argument("--service-preview",action="store_true",help="print a real field-service panel")
    p.add_argument("--route",type=str.upper,default="",help="U/D history for snapshot or practice mode")
    args=p.parse_args()
    frame_interval=tick_interval(args.speed)
    if args.graphics!="ascii" and hasattr(sys.stdout,"reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    seed=args.seed if args.seed is not None else random.SystemRandom().randrange(1,10**9)
    if args.practice_fork is not None:
        required=args.practice_fork-1
        if any(c not in "UD" for c in args.route) or len(args.route)>required:
            p.error("--route must contain only U/D choices for earlier forks")
        practice_choices=args.route.ljust(required,"U")
    elif args.snapshot is None and args.route:
        p.error("--route is only valid with --snapshot or --practice-fork")
    if args.chart_preview or args.terrain_preview:
        g=chart_preview(seed,args.graphics)
        if args.terrain_preview:
            g.chart_page="terrain";g.chart_sector=1
        print(g.render());return
    if args.service_preview:
        g=service_practice(seed,args.graphics)
        g.finish_service();g.menu_open=True
        print(g.render());return
    if args.snapshot is not None:
        g=Game(seed,graphics=args.graphics)
        g.mile=clip(args.snapshot,0,LENGTH-W)
        required=sum(f<=g.wx for f in FORKS)
        if any(c not in "UD" for c in args.route) or len(args.route)>required:
            p.error("--route must consist of U/D choices for forks already reached")
        g.choices=list(args.route.ljust(required,"U"))
        g.route=Route(seed,g.choices)
        if required and g.wx-FORKS[required-1]<FORK_MERGE:
            g.y=6 if g.choices[-1]=="U" else 18
        g.y=g.route.safe(g.wx,g.y)
        print(g.render()); return
    size=shutil.get_terminal_size((80,25))
    if size.columns<80 or size.lines<25:
        print("Set your terminal to at least 80 columns by 25 rows.")
        return 1
    practice_mode=args.practice_fork is not None or args.practice_service or args.practice_secret is not None or args.practice_chart or args.practice_combat or args.practice_shots
    try:
        with Terminal(args.palette) as term:
            while True:
                cp=read_checkpoint() if not practice_mode else None
                if args.practice_fork is not None:
                    g=practice_game(seed,args.practice_fork,practice_choices,args.graphics,args.assist or args.demo)
                elif args.practice_combat or args.practice_shots:
                    g=combat_practice(seed,args.graphics,args.assist)
                    if args.practice_shots:g.route.enemies=[]
                elif args.practice_chart:
                    g=chart_preview(seed,args.graphics)
                elif args.practice_secret is not None:
                    g=secret_practice(seed,args.practice_secret,args.graphics,args.assist)
                elif args.practice_service:
                    g=service_practice(seed,args.graphics,args.assist,args.auto_menu)
                elif args.demo:
                    g=Game(seed,True,graphics=args.graphics,auto_menu=args.auto_menu)
                else:
                    term.show(intro(seed,cp,args.graphics))
                    while True:
                        keys=term.keys()
                        if "q" in keys or "esc" in keys:return
                        if "n" in keys:
                            seed=random.SystemRandom().randrange(1,10**9);term.show(intro(seed,cp,args.graphics))
                        if "enter" in keys:
                            g=Game(seed,args.assist,graphics=args.graphics,auto_menu=args.auto_menu);break
                        if "r" in keys and cp:
                            seed=cp["seed"];g=Game(seed,args.assist,cp,args.graphics,auto_menu=args.auto_menu);break
                        time.sleep(.06)
                g.auto_menu=args.auto_menu
                pending=[]
                while not g.quit:
                    start=time.monotonic()
                    keys=pending+term.keys()
                    if g.finished and "enter" in keys:break
                    if args.demo and not g.finished:keys+=demo_keys(g)
                    g.step(keys)
                    if g.new_checkpoint:
                        if not args.demo and not g.practice:write_checkpoint(g.new_checkpoint)
                        g.new_checkpoint=None
                    term.show(g.render())
                    if not g.quit:
                        pending=wait_for_tick(term,g,start+frame_interval)
                if args.demo or practice_mode:return
    except (RuntimeError,OSError) as exc:
        print(exc,file=sys.stderr);return 1
    except KeyboardInterrupt:return 0

if __name__=="__main__":sys.exit(main())
