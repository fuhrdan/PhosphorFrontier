#!/usr/bin/env python3
"""Original 1980s-style text-terminal expedition. No external assets."""
import argparse
import json
import os
import random
import shutil
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from terminal import Terminal, PALETTES
from graphics import art, sprite, occupied, surface, bolt, MODES, landing_gear
from terrain import build, FIXED, LENGTH, ROUTE_REVISION, ENTRANCE_END

W, H = 80, 24
TICK = .095 / .8  # 20% fewer game ticks per second than v0.5.0
SAVE = Path(__file__).with_name("FRONTIER.DAT")
SPRITES = art()
SHIP = SPRITES["ship"]
SHIP_HALF = len(SHIP[0])//2
SHIP_HEIGHT = len(SHIP)
LAND_HEIGHT = SHIP_HEIGHT+1
GROUNDED = {"gun","rest_bat"}
CEILING = {"crawler"}
DIRS={"7":(-1,-1),"8":(0,-1),"9":(1,-1),
      "4":(-1,0),"5":(0,0),"6":(1,0),
      "1":(-1,1),"2":(0,1),"3":(1,1),
      "up":(0,-1),"down":(0,1),"left":(-1,0),"right":(1,0)}
GUNS={"s":(-1,0),"d":(1,0),"e":(1,-1),"c":(1,1)}
SHOOT_PERIOD={"gun":42,"sentinel":22}

def clip(n,lo,hi): return max(lo,min(hi,n))

@dataclass
class Enemy:
    x: int
    y: int
    kind: str
    hp: int
    born: int
    phase: int=0
    alive: bool=True

@dataclass
class Bolt:
    x: int
    y: int
    dx: int
    dy: int
    enemy: bool=False
    ttl: int=90

class Route:
    def __init__(self,seed):
        self.seed=seed
        self.top,self.bottom,self.fixed,self.shelves,self.narrow_zones=build(seed)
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
        for i,(x,k) in enumerate(sorted(placements)):
            width=len(SPRITES[k][0])//2
            if k in GROUNDED or k in CEILING:
                edge=self.bottom if k in GROUNDED else self.top
                candidates=[j for j in range(max(width,x-12),min(LENGTH-width-2,x+13)) if 0<=edge[j]<H and len(set(edge[j-width:j+width+2]))==1]
                if candidates:x=min(candidates,key=lambda j:abs(j-x))
                elif k in GROUNDED:k="bat"
                else:k="cutter"
            y=(self.bottom[x]-len(SPRITES[k]) if k in GROUNDED else self.top[x]+1 if k in CEILING
               else (self.top[x]+self.bottom[x]-len(SPRITES[k]))//2)
            self.enemies.append(Enemy(x,y,k,2 if k in ("gun","eel","crawler","turtle") else 1,x,i*7))
        x=LENGTH-20
        self.enemies.append(Enemy(x,10,"sentinel",8,x,15))

    def clear(self,x,y):
        return 0<=x<LENGTH and max(self.top[x],self.top[min(x+1,LENGTH-1)])<y<min(self.bottom[x],self.bottom[min(x+1,LENGTH-1)])

    def fit(self,x,y):
        return all(self.clear(v,r) for v in range(x-SHIP_HALF,x+SHIP_HALF+1) for r in range(y,y+SHIP_HEIGHT))

    def flat(self,x):
        # The two landing legs span three cells. A shorter shelf is legal
        # if the five-cell body is clear of adjacent slopes.
        return (SHIP_HALF+1<=x<LENGTH-SHIP_HALF-1
                and self.bottom[x]<H
                and len(set(self.bottom[x-1:x+3]))==1
                and self.fit(x,self.bottom[x]-LAND_HEIGHT)
                and self.gear_clear(x,self.bottom[x]-LAND_HEIGHT))

    def gear_clear(self,x,y):
        return all(self.clear(v,y+SHIP_HEIGHT) for v in (x-1,x+1))

    def landing_y(self,x):
        return self.bottom[x]-LAND_HEIGHT

    def safe(self,x,y):
        candidates=[r for r in range(H-SHIP_HEIGHT+1) if self.fit(x,r)]
        return min(candidates,key=lambda r:abs(r-y)) if candidates else y

    def edge(self,x,upper=False,mode="unicode"):
        ys=self.top if upper else self.bottom
        return surface(mode,ys[x],ys[min(x+1,LENGTH-1)])

class Game:
    def __init__(self,seed=1,assist=False,checkpoint=None,graphics="unicode"):
        self.route=Route(seed)
        self.graphics=graphics
        self.art=art(graphics)
        self.seed=seed
        self.assist=assist
        self.mile=0
        self.x=15
        self.y=self.route.safe(self.wx,11)
        self.dx,self.dy=0,0
        self.tick=0
        self.hull=2
        self.landed=False
        self.gear=False
        self.repaired=False
        self.repair=0
        self.cooldown=0
        self.shots=[]
        self.next_fire=0
        self.pause=False
        self.finished=False
        self.win=False
        self.reason=""
        self.quit=False
        self.new_checkpoint=None
        if checkpoint:
            self.mile=clip(int(checkpoint["mile"]),0,LENGTH-W)
            self.x=clip(int(checkpoint["x"]),7,60)
            self.y=self.route.safe(self.wx,int(checkpoint["y"]))
            if self.route.flat(self.wx):
                self.y=self.route.landing_y(self.wx)
                self.landed=True
                self.gear=True
                self.repaired=True
            for en in self.route.enemies:
                if en.born<self.mile: en.alive=False

    @property
    def wx(self): return self.mile+self.x

    def craft(self):
        # One-row, five-cell literal scout; the rear cell shows damage.
        body=self.art["ship" if self.hull==2 else "damaged"]
        return body+(landing_gear(self.graphics),) if self.gear or self.landed else body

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
            self.dy=1
            self.cooldown=9
            self.repair=0

    def land(self):
        self.y=self.route.landing_y(self.wx)
        self.dx=self.dy=0
        self.landed=True
        self.gear=True
        self.repaired=False
        self.repair=0

    def fire(self,dx,dy):
        if (dx,dy) not in GUNS.values() or self.tick<self.next_fire or self.landed: return
        x=self.wx+((SHIP_HALF+1)*dx if dx else 0)
        y=self.y+(SHIP_HEIGHT if dy>0 else -1 if dy<0 else 0)
        if self.route.clear(x,y):
            self.shots.append(Bolt(x-dx,y-dy,dx,dy))
            self.next_fire=self.tick+3

    def step(self,keys=()):
        for k in keys:
            if k in ("esc","q"):
                self.quit=True
                return
            if k=="p": self.pause=not self.pause
        if self.pause or self.finished: return
        self.tick+=1
        self.cooldown=max(0,self.cooldown-1)
        for k in keys:
            if k in DIRS and not self.landed:
                self.dx,self.dy=DIRS[k]
            elif k in GUNS:
                self.fire(*GUNS[k])
            elif k=="t" and self.landed and self.repaired:
                self.landed=False
                self.gear=False
                self.y=max(self.route.top[self.wx]+1,self.y-1)
                self.dx,self.dy=0,-1
        if self.landed:
            if not self.repaired:
                self.repair+=1
                if self.repair>=15:
                    self.hull=2
                    self.repaired=True
                    self.new_checkpoint={"route_revision":ROUTE_REVISION,"seed":self.seed,"mile":self.mile,"x":self.x,"y":self.y}
            return
        if self.mile<LENGTH-W:
            self.mile+=1
        if self.tick%2==0:
            self.x=clip(self.x+self.dx,7,60)
            dy=1 if self.hull==1 else self.dy
            # If damaged, descent cannot be cancelled but horizontal steering
            # stays responsive; choose a suitable flat surface below.
            # The open approach has screen limits, not invisible terrain.
            ny=clip(self.y+dy,0,H-SHIP_HEIGHT)
            if dy>0 and self.route.flat(self.wx) and ny>=self.route.landing_y(self.wx) and self.y<=self.route.landing_y(self.wx):
                self.land()
                return
            self.y=ny
        # Extend the landing legs during the final descent; retract on
        # leveling out, climbing, or taking off. Avoid drawing into terrain.
        descending=self.hull==1 or self.dy>0
        self.gear=(descending and self.route.bottom[self.wx]<H
                   and self.y>=self.route.landing_y(self.wx)-2
                   and self.route.gear_clear(self.wx,self.y))
        if not self.route.fit(self.wx,self.y):
            if self.assist:
                self.y=self.route.safe(self.wx,self.y)
                self.dy=0
            else:
                self.damage("You struck the terrain.",fatal=True)
                return
        self.advance_enemies()
        self.advance_bolts()

    def enemy_cells(self,e):
        return {(e.x+dx,e.y+dy) for dx,dy in occupied(e.kind,self.graphics,self.tick,e.phase)}

    def ship_cells(self):
        return {(self.wx+i-len(row)//2,self.y+j) for j,row in enumerate(self.craft())
                for i,ch in enumerate(row) if ch!=" "}

    def enemy_frame(self,e):
        return sprite(e.kind,self.graphics,self.tick,e.phase)

    def advance_enemies(self):
        for e in self.route.enemies:
            if not e.alive or e.born>self.mile+W or e.x<self.mile-7:continue
            # Resting bats wake and fly only when the scout comes close.
            if e.kind=="rest_bat" and abs(e.x-self.wx)<17:
                e.kind="bat";e.y=max(self.route.top[e.x]+1,e.y-1)
            if e.kind=="float" and self.tick%6==0:
                e.x-=1
                e.y+=1 if (self.tick//21+e.phase)%2==0 else -1
            elif e.kind in ("cutter","bat") and self.tick%4==0:
                e.x-=2 if e.kind=="cutter" else 1
                e.y+=(self.y>e.y)-(self.y<e.y)
            elif e.kind in ("eel","fish","turtle") and self.tick%5==0:
                e.x-=1
                e.y+=1 if (self.tick//30+e.phase)%2==0 else -1
            elif e.kind=="sentinel" and self.tick%12==0:
                e.y=clip(e.y+(1 if self.tick//80%2==0 else -1),5,16)
            if e.x<0:e.alive=False;continue
            rows=self.enemy_frame(e)
            span=range(max(0,e.x-len(rows[0])//2),min(LENGTH,e.x+(len(rows[0])+1)//2+1))
            high=max(self.route.top[v] for v in span)+1
            low=min(self.route.bottom[v] for v in span)-len(rows)
            if e.kind in GROUNDED:e.y=low
            elif e.kind in CEILING:e.y=high
            else:e.y=clip(e.y,high,low)
            if self.enemy_cells(e)&self.ship_cells():
                self.damage("Your craft collided with a hostile object.")
                if e.kind!="sentinel":e.alive=False
            # Only armed sentries and the final sentinel shoot. Creatures
            # threaten the scout through movement and physical contact.
            period=SHOOT_PERIOD.get(e.kind,0)
            if e.alive and period and (self.tick+e.phase)%period==0 and self.wx<e.x<self.mile+W:
                y=e.y if e.kind=="gun" else e.y+len(rows)//2
                dx,dy=(-1,0)
                if e.kind=="gun" and self.y<e.y:dx,dy=(-1,-1)
                self.shots.append(Bolt(e.x-len(rows[0])//2,y,dx,dy,True))

    def advance_bolts(self):
        live=[]
        for b in self.shots:
            b.ttl-=1
            hit=False
            for _ in range(2 if b.dx and not b.enemy else 1):
                b.x+=b.dx;b.y+=b.dy
                if not self.route.clear(b.x,b.y) or not self.mile<=b.x<self.mile+W:
                    hit=True;break
                if b.enemy:
                    if (b.x,b.y) in self.ship_cells():
                        self.damage("Your craft was hit by enemy fire.")
                        hit=True;break
                else:
                    for e in self.route.enemies:
                        if e.alive and abs(e.x-b.x)<=len(SPRITES[e.kind][0])//2 and e.y<=b.y<e.y+len(SPRITES[e.kind]) and (b.x,b.y) in self.enemy_cells(e):
                            e.hp-=1;hit=True
                            if e.hp<=0:
                                e.alive=False
                                if e.kind=="sentinel":
                                    self.finished=self.win=True
                                    self.reason="The expedition is complete."
                            break
                    if hit:break
            if not hit and b.ttl>0:live.append(b)
        self.shots=live

    def render(self):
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
        for e in self.route.enemies:
            if e.alive:
                for j,r in enumerate(self.enemy_frame(e)):
                    paint(e.x-self.mile-len(r)//2,e.y+j,r)
        for b in self.shots:
            paint(b.x-self.mile,b.y,bolt(self.graphics,b.enemy,b.dx,b.dy))
        for j,r in enumerate(self.craft()):
            paint(self.x-SHIP_HALF,self.y+j,r)
        status=f"Mile: {self.mile:4d}  Hull: {'■'*self.hull if self.graphics!='ascii' else '#'*self.hull:<2}    PHOSPHOR FRONTIER     {max(0,LENGTH-W-self.mile):4d} miles remaining"
        if self.gear and not self.landed:status=f"Mile: {self.mile:4d}  Landing gear down - descend onto a flat ledge."
        if self.hull==1 and not self.landed:status=f"Mile: {self.mile:4d}            D A M A G E D - LAND QUICKLY"
        if self.landed:
            status=f"Mile: {self.mile:4d}   Craft ready. Mile recorded. Press T to take off." if self.repaired else f"Mile: {self.mile:4d}   Repairing craft..."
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
        if rev!=ROUTE_REVISION and not (rev==2 and x>=ENTRANCE_END):return None
        route=Route(o["seed"])
        if route.flat(x) and o["y"]==route.landing_y(x):
            return dict(o,route_revision=ROUTE_REVISION)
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
          
          8:"A journey through the forbidden deep.",
          10:"7 8 9       Keypad sets the flight direction.",
          11:"4 5 6       5 levels out; arrows also work.",
          12:"1 2 3       S fires backward; D fires forward.",
          14:"E fires up-right; C fires down-right. Enemy shots: *",
          16:"One hit damages your craft. Descend onto a flat ledge to repair.",
          17:"T takes off. P pauses. ESC returns to this screen.",
          20:"Press ENTER to begin the expedition.",
          23:f"Route seed: {seed}  |  N: new seed  |  Q: quit"}
    if checkpoint:
        rows[21]=f"Press R to resume near mile {checkpoint['mile']}."
    return centered(rows)

def demo_keys(game):
    if game.landed:return ["t"] if game.repaired else []
    target=game.route.safe(min(LENGTH-SHIP_HALF-2,game.wx+3),game.y)
    if target==game.y:
        v=min(LENGTH-1,game.wx+4)
        target=(game.route.top[v]+game.route.bottom[v])//2
    boss=game.route.enemies[-1]
    if boss.x-game.wx<60:target=boss.y
    target=game.route.safe(game.wx,target)
    return ["8" if game.y>target else "2" if game.y<target else "5","d"]

def main():
    p=argparse.ArgumentParser(description="Phosphor Frontier - classic character terminal build.")
    p.add_argument("--seed",type=int)
    p.add_argument("--palette",choices=PALETTES,default="default")
    p.add_argument("--graphics",choices=MODES,default="unicode",help="unicode: stock geometric glyphs; cp437: DOS glyphs; ascii: 7-bit fallback")
    p.add_argument("--assist",action="store_true")
    p.add_argument("--demo",action="store_true")
    p.add_argument("--snapshot",type=int,metavar="MILE")
    args=p.parse_args()
    if args.graphics!="ascii" and hasattr(sys.stdout,"reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    seed=args.seed if args.seed is not None else random.SystemRandom().randrange(1,10**9)
    if args.snapshot is not None:
        g=Game(seed,graphics=args.graphics)
        g.mile=clip(args.snapshot,0,LENGTH-W);g.y=g.route.safe(g.wx,g.y)
        print(g.render()); return
    size=shutil.get_terminal_size((80,25))
    if size.columns<80 or size.lines<25:
        print("Set your terminal to at least 80 columns by 25 rows.")
        return 1
    try:
        with Terminal(args.palette) as term:
            while True:
                cp=read_checkpoint()
                if args.demo:
                    g=Game(seed,True,graphics=args.graphics)
                else:
                    term.show(intro(seed,cp,args.graphics))
                    while True:
                        keys=term.keys()
                        if "q" in keys or "esc" in keys:return
                        if "n" in keys:
                            seed=random.SystemRandom().randrange(1,10**9);term.show(intro(seed,cp,args.graphics))
                        if "enter" in keys:
                            g=Game(seed,args.assist,graphics=args.graphics);break
                        if "r" in keys and cp:
                            seed=cp["seed"];g=Game(seed,args.assist,cp,args.graphics);break
                        time.sleep(.06)
                while not g.quit:
                    start=time.monotonic()
                    keys=term.keys()
                    if g.finished and "enter" in keys:break
                    if args.demo and not g.finished:keys+=demo_keys(g)
                    g.step(keys)
                    if g.new_checkpoint:
                        if not args.demo:write_checkpoint(g.new_checkpoint)
                        g.new_checkpoint=None
                    term.show(g.render())
                    time.sleep(max(0,TICK-(time.monotonic()-start)))
                if args.demo:return
    except (RuntimeError,OSError) as exc:
        print(exc,file=sys.stderr);return 1
    except KeyboardInterrupt:return 0

if __name__=="__main__":sys.exit(main())
