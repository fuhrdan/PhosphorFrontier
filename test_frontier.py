import unittest
import tempfile
from unittest.mock import patch
from frontier import *

class ClassicTests(unittest.TestCase):
    def test_mixed_route(self):
        a,b,c=Route(1),Route(1),Route(2)
        self.assertEqual(a.top,b.top)
        self.assertEqual(a.bottom,b.bottom)
        for i,j,_ in FIXED:
            self.assertEqual(a.top[i:j],c.top[i:j])
            self.assertEqual(a.bottom[i:j],c.bottom[i:j])
        self.assertNotEqual(a.top,c.top)
        for seed in range(75):
            r=Route(seed)
            self.assertTrue(all(f-t>=7 for t,f in zip(r.top,r.bottom)))
            self.assertTrue(all(abs(a-b)<=1 for a,b in zip(r.bottom,r.bottom[1:])))
            self.assertTrue(all(abs(a-b)<=1 for a,b in zip(r.top,r.top[1:])))
    def test_persistent_direction(self):
        g=Game();g.step(["8"]);y=g.y
        g.step();g.step();g.step()
        self.assertLess(g.y,y)
        self.assertEqual(g.dy,-1)
        g.step(["5"]);y=g.y
        g.step();g.step();self.assertEqual(g.y,y)
    def test_damage_and_descent(self):
        g=Game();g.damage("hit");self.assertEqual(g.hull,1)
        g.step(["8"]);y=g.y;g.step();self.assertGreater(g.y,y)
        g.cooldown=0;g.damage("hit");self.assertTrue(g.finished)
    def test_land_repair_and_restart(self):
        g=Game(42)
        g.route.enemies=[]
        g.x=next(x for x in range(8,56) if all(g.route.flat(x+i) for i in range(4)))
        g.damage("hit");g.y=g.route.landing_y(g.wx)-1
        for _ in range(3):g.step(["2"])
        self.assertTrue(g.landed)
        mile=g.mile
        for _ in range(16):g.step()
        self.assertEqual(g.hull,2)
        self.assertTrue(g.repaired)
        self.assertEqual(g.mile,mile)
        cp=g.new_checkpoint
        self.assertIsNotNone(cp)
        resumed=Game(42,checkpoint=cp)
        self.assertTrue(resumed.landed)
        self.assertEqual(resumed.mile,mile)
        g.step(["t"]);self.assertFalse(g.landed)
    def test_flat_only(self):
        g=Game()
        g.x=47;g.mile=0
        x=next(x for x in range(35,59) if not g.route.flat(x))
        g.x=x-1
        g.y=g.route.landing_y(x);g.tick=1
        g.step(["2"])
        self.assertFalse(g.landed)
    def test_assist(self):
        g=Game(assist=True);g.damage("hit",fatal=True);self.assertEqual(g.hull,2)
    def test_render(self):
        for m in (0,250,600,1100,1600):
            g=Game(42);g.mile=m;g.y=g.route.safe(g.wx,g.y)
            frame=g.render();self.assertFalse(frame.isascii())
            self.assertEqual(len(frame.splitlines()),25)
            self.assertTrue(all(len(s)==80 for s in frame.splitlines()))
            self.assertNotIn("HULL:",frame)
            self.assertNotIn("."*6,frame)
    def test_graphics_modes(self):
        from graphics import art
        for mode in ("unicode","cp437","ascii"):
            g=Game(42,graphics=mode)
            frame=g.render()
            self.assertTrue(all(len(row)==80 for row in frame.splitlines()))
            if mode=="ascii":
                self.assertTrue(frame.isascii())
            if mode=="cp437":
                frame.encode("cp437")
            if mode=="unicode":
                self.assertIn("≡╬▣▰▶",frame)
            table=art(mode)
            self.assertEqual(set(table),{"ship","damaged","float","cutter","eel","gun","crawler","sentinel","bat","rest_bat","turtle","fish"})
            for sprite in table.values():
                self.assertTrue(all(len(row)==len(sprite[0]) for row in sprite))
        self.assertTrue(all(ord(c)<0x10000 for row in art().values() for line in row for c in line))
    def test_stock_glyphs(self):
        from graphics import FRAMES, sprite, occupied
        self.assertEqual(sprite("bat","unicode",0),("◢●◣",))
        self.assertEqual(sprite("bat","unicode",5),("◥●◤",))
        self.assertEqual(len(sprite("ship")[0]),5)
        self.assertEqual(len(sprite("ship")),1)
        for mode,table in FRAMES.items():
            for key,frames in table.items():
                for frame in frames:
                    self.assertTrue(all(len(r)==len(frames[0][0]) for r in frame))
                    self.assertTrue(all(not (0xe000<=ord(c)<=0xf8ff) for row in frame for c in row))
                    if mode=="cp437":"".join(frame).encode("cp437")
                    if mode=="ascii":self.assertTrue("".join(frame).isascii())
    def test_resting_bat_wakes(self):
        g=Game(42)
        bat=Enemy(g.wx+12,g.y+2,"rest_bat",1,g.wx+12)
        g.route.enemies=[bat];g.advance_enemies()
        self.assertEqual(bat.kind,"bat")
    def test_exact_ship_collision(self):
        g=Game()
        self.assertEqual(len(g.ship_cells()),5)
        self.assertFalse((g.wx,g.y+1) in g.ship_cells())
        g.route.enemies=[]
        g.shots=[Bolt(g.wx+5,g.y+1,-1,0,True)]
        g.advance_bolts()
        self.assertEqual(g.hull,2)
    def test_speed(self):
        self.assertAlmostEqual(1/TICK, .8/.095)
    def test_four_shot_keys(self):
        self.assertEqual(GUNS, {"s":(-1,0),"d":(1,0),"e":(1,-1),"c":(1,1)})
        for key,direction in GUNS.items():
            g=Game(42)
            g.route.enemies=[]
            g.step([key])
            self.assertEqual(len(g.shots),1,key)
            self.assertEqual((g.shots[0].dx,g.shots[0].dy),direction)
        for key in ("space","a","w","x","z"):
            g=Game()
            g.route.enemies=[]
            g.step([key])
            self.assertEqual(g.shots,[],key)
        g=Game();g.fire(0,1);self.assertEqual(g.shots,[])
    def test_enemy_fire(self):
        from graphics import bolt,FRAMES
        for mode in MODES:
            self.assertEqual(bolt(mode,True,-1,0),"*")
            self.assertTrue(all("*" not in row for frames in FRAMES[mode].values() for frame in frames for row in frame))
            g=Game(42,graphics=mode);g.route.enemies=[]
            g.shots=[Bolt(g.wx+10,g.y,-1,0,True)]
            self.assertIn("*",g.render())
        self.assertEqual(set(SHOOT_PERIOD),{"gun","sentinel"})
        for kind in SPRITES:
            if kind in ("ship","damaged"):continue
            g=Game()
            x=g.wx+25
            g.route.enemies=[Enemy(x,g.y,kind,2,x,0)]
            if kind in SHOOT_PERIOD:
                g.tick=SHOOT_PERIOD[kind]
                g.advance_enemies()
                self.assertTrue(any(b.enemy for b in g.shots),kind)
            else:
                for tick in range(1,150):
                    g.tick=tick
                    g.advance_enemies()
                self.assertFalse(any(b.enemy for b in g.shots),kind)
    def test_route_difficulty_and_reachability(self):
        # For each seed, check full-route terrain-only navigation at a fixed
        # horizontal screen position, with vertical motion every other tick.
        for seed in range(100):
            r=Route(seed)
            eligible=sum(r.flat(i) for i in range(LENGTH))/LENGTH
            self.assertGreater(eligible,.10,seed)
            self.assertLess(eligible,.28,seed)
            self.assertTrue(any(b-a<=8 for a,b in zip(r.top,r.bottom)),seed)
            reachable={Game(seed).y}
            for x in range(16,LENGTH-SHIP_HALF-1):
                candidates=set(range(max(r.top[x-2:x+4])+1,min(r.bottom[x-2:x+4])))
                if (x-15)%2==0:
                    reachable={y+dy for y in reachable for dy in (-1,0,1)}
                reachable &= candidates
                self.assertTrue(reachable,(seed,x))
    def test_landing_gear(self):
        for mode in MODES:
            g=Game(42,graphics=mode)
            g.route.enemies=[]
            g.x=next(x for x in range(8,55) if all(g.route.flat(x+i) for i in range(5)))
            g.y=g.route.landing_y(g.wx)-2
            g.step(["2"])
            self.assertFalse(g.gear)
            self.assertFalse(g.landed)
            self.assertEqual(len(g.craft()),1)
            self.assertFalse((g.wx-1,g.y+1) in g.ship_cells())
            self.assertFalse((g.wx+1,g.y+1) in g.ship_cells())
            for i in range(6):
                g.step(["2"])
                if g.landed:break
            self.assertTrue(g.landed)
            self.assertEqual(g.y+1,g.route.bottom[g.wx]-1)
            self.assertTrue(g.gear)
            self.assertEqual(g.craft()[1]," L L " if mode=="ascii" else " ╧ ╧ ")
            self.assertTrue((g.wx-1,g.y+1) in g.ship_cells())
            self.assertTrue((g.wx+1,g.y+1) in g.ship_cells())
            for _ in range(16):g.step()
            self.assertEqual(g.new_checkpoint["route_revision"],ROUTE_REVISION)
            self.assertTrue(g.repaired)
            g.step(["t"])
            self.assertFalse(g.landed)
            self.assertFalse(g.gear)
            self.assertEqual(len(g.craft()),1)
    def test_short_shelf(self):
        r=Route(42)
        x=next(x for x in range(3,LENGTH-3) if r.flat(x) and len(set(r.bottom[x-2:x+4]))>1)
        self.assertEqual(len(set(r.bottom[x-1:x+3])),1)
        self.assertTrue(r.fit(x,r.landing_y(x)))
        self.assertTrue(r.gear_clear(x,r.landing_y(x)))
    def test_open_approach(self):
        for mode in MODES:
            g=Game(42,graphics=mode)
            r=g.route
            self.assertTrue(all(r.top[x]==-1 for x in range(60)))
            self.assertTrue(all(r.bottom[x]==H for x in range(31)))
            self.assertFalse(any(r.flat(x) for x in range(31)))
            self.assertTrue(r.fit(g.wx,0))
            self.assertTrue(r.fit(g.wx,H-1))
            frame=g.render().splitlines()
            for y,row in enumerate(frame[:-1]):
                for x,ch in enumerate(row[:30]):
                    self.assertEqual(ch,g.craft()[0][x-13] if y==g.y and 13<=x<18 else " ")
            self.assertTrue(any(ch!=" " for row in frame[:8] for ch in row[66:]))
            self.assertTrue(any(r.flat(x) for x in range(37,47)))
            g.route.enemies=[]
            g.y=0
            for _ in range(4):g.step(["8"])
            self.assertEqual(g.y,0)
            self.assertFalse(g.finished)
            g.y=H-1
            for _ in range(4):g.step(["2"])
            self.assertEqual(g.y,H-1)
            self.assertFalse(g.gear)
            self.assertFalse(g.landed)
            self.assertFalse(g.finished)
    def test_checkpoint_entrance_revision(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"FRONTIER.DAT"
            with patch("frontier.SAVE",path):
                r=Route(42)
                # The old starting shelf does not exist anymore.
                write_checkpoint(dict(route_revision=2,seed=42,mile=0,x=25,y=15))
                self.assertIsNone(read_checkpoint())
                x=next(x for x in range(80,130) if r.flat(x))
                cp=dict(route_revision=2,seed=42,mile=x-20,x=20,y=r.landing_y(x))
                write_checkpoint(cp)
                upgraded=read_checkpoint()
                self.assertEqual(upgraded["route_revision"],ROUTE_REVISION)
                self.assertTrue(Game(42,checkpoint=upgraded).landed)
    def test_full_assisted_demo(self):
        for seed in (1,42,90):
            g=Game(seed,True)
            for _ in range(6000):
                g.step(demo_keys(g))
                if g.finished:break
            self.assertTrue(g.win)

    def test_forks_exact_distance_and_gate(self):
        from terrain import FORKS,START_X,METERS_PER_COLUMN
        self.assertEqual([(f-START_X)*METERS_PER_COLUMN for f in FORKS],[1500,3000,4500,6000,7500])
        for y,c in ((6,"U"),(18,"D")):
            g=Game(42)
            g.route.enemies=[]
            g.mile=FORKS[0]-g.x-1
            g.y=11
            g.step()
            self.assertEqual(g.wx,FORKS[0])
            self.assertEqual(g.choices,[])
            for _ in range(4):g.step()
            self.assertEqual(g.wx,FORKS[0])
            g.y=y
            g.step()
            self.assertEqual(g.choices,[c])
            self.assertTrue(g.route.fit(g.wx,g.y))
            self.assertEqual(g.route.choices,(c,))

    def test_branch_history_and_clearance(self):
        f=FORKS[0]
        a,b=Route(42,("U",)),Route(42,("D",))
        self.assertEqual(a.top[:f],b.top[:f])
        self.assertEqual(a.bottom[:f],b.bottom[:f])
        self.assertNotEqual(a.top[f+65:f+240],b.top[f+65:f+240])
        self.assertNotEqual(a.bottom[f+65:f+240],b.bottom[f+65:f+240])
        self.assertEqual(a.top,Route(42,("U",)).top)
        self.assertFalse(a.fit(f+12,11))
        self.assertTrue(a.fit(f+12,6))
        self.assertTrue(a.fit(f+12,18))
        self.assertTrue(a.fit(f+FORK_MERGE+1,6))
        self.assertFalse(a.fit(f+FORK_MERGE+1,18))
        self.assertFalse(b.fit(f+FORK_MERGE+1,6))
        self.assertTrue(b.fit(f+FORK_MERGE+1,18))
        pending=Route(42)
        self.assertEqual(a.top[:f+FORK_SHARED],pending.top[:f+FORK_SHARED])
        self.assertEqual(b.bottom[:f+FORK_SHARED],pending.bottom[:f+FORK_SHARED])
        self.assertTrue(all(a.islands[k]==pending.islands[k]==b.islands[k] for k in range(f+4,f+FORK_SHARED)))
        c,d=Route(42,("U","U")),Route(42,("D","U"))
        self.assertNotEqual(c.top[FORKS[1]+65:FORKS[1]+240],d.top[FORKS[1]+65:FORKS[1]+240])

    def test_both_paths_reachable(self):
        import itertools
        # Verify all 32 histories on three seeds with normal vertical speed.
        for seed in (1,42,90):
            for choices in itertools.product("UD",repeat=len(FORKS)):
                r=Route(seed,choices)
                possible={11}
                for x in range(16,LENGTH-SHIP_HALF-1):
                    if (x-15)%2==0:
                        possible={y+dy for y in possible for dy in (-1,0,1)}
                    possible={y for y in possible if r.fit(x,y)}
                    if x in FORKS:
                        c=choices[FORKS.index(x)]
                        possible={y for y in possible if y<=UPPER_MAX} if c=="U" else {y for y in possible if y>=LOWER_MIN}
                    self.assertTrue(possible,(seed,choices,x))

    def test_spider_drops_and_thread(self):
        g=Game(42,graphics="ascii")
        g.mile=75
        x=g.wx+20
        e=Enemy(x,0,"crawler",2,x)
        g.route.enemies=[e]
        g.advance_enemies()
        self.assertEqual(e.spider_state,"warning")
        start=e.y
        for t in range(1,16):
            g.tick=t
            g.advance_enemies()
        self.assertGreater(e.y,start)
        self.assertIn(e.spider_state,("dropping","waiting"))
        self.assertGreaterEqual(e.thread_top,0)
        self.assertIn("|",g.render())
        self.assertFalse(g.shots)

    def test_branch_checkpoint(self):
        with tempfile.TemporaryDirectory() as d:
            with patch("frontier.SAVE",Path(d)/"FRONTIER.DAT"):
                r=Route(42,("D",))
                x=next(x for x in range(FORKS[0]+65,FORKS[1]-40) if r.flat(x))
                cp=dict(route_revision=ROUTE_REVISION,seed=42,mile=x-15,x=15,y=r.landing_y(x),choices=["D"])
                write_checkpoint(cp)
                actual=read_checkpoint()
                self.assertEqual(actual["choices"],["D"])
                g=Game(42,checkpoint=actual)
                self.assertTrue(g.landed)
                self.assertEqual(g.route.top,r.top)
                write_checkpoint(dict(cp,choices=[]))
                self.assertIsNone(read_checkpoint())

    def test_spider_lifecycle(self):
        g=Game(42)
        g.mile=75
        x=g.wx+20
        e=Enemy(x,0,"crawler",2,x)
        g.route.enemies=[e]
        g.advance_enemies()
        start=e.y
        self.assertEqual(e.spider_state,"warning")
        for _ in range(3):
            g.tick+=1;g.advance_enemies()
        self.assertEqual(e.y,start)
        for _ in range(60):
            g.tick+=1;g.advance_enemies()
        self.assertEqual(e.spider_state,"waiting")
        g.mile=x
        for _ in range(60):
            g.tick+=1;g.advance_enemies()
        self.assertEqual(e.spider_state,"hanging")
        self.assertEqual(e.thread_top,-1)
        self.assertEqual(e.y,start)

    def test_bats_scatter(self):
        g=Game()
        e=Enemy(g.wx+20,11,"bat",1,g.wx+20)
        g.route.enemies=[e]
        g.shots=[Bolt(e.x-5,e.y,1,0)]
        x,y=e.x,e.y
        g.tick=3;g.advance_enemies()
        self.assertGreater(e.x,x)
        self.assertLess(e.y,y)
        self.assertGreater(e.flee_ticks,0)
        self.assertFalse(any(b.enemy for b in g.shots))

    def test_branch_biomes_and_water(self):
        f=FORKS[0]
        upper,lower=Route(42,"U"),Route(42,"D")
        self.assertFalse(upper.water)
        self.assertGreater(len(lower.water),20)
        self.assertEqual(upper.biome(f+150),"ROOSTS")
        self.assertEqual(lower.biome(f+150),"FLOODED")
        self.assertTrue(any(e.kind=="crawler" and f+122<=e.born<FORKS[1]-36 for e in upper.enemies))
        self.assertTrue(any(e.kind=="rest_bat" and f+122<=e.born<FORKS[1]-36 for e in upper.enemies))
        fish=[e for e in lower.enemies if e.habitat]
        self.assertEqual({e.kind for e in fish},{"fish","eel","turtle"})
        for e in fish:
            lo,hi,y=e.habitat
            self.assertTrue(lo<=e.x<=hi and e.y>y)
        for mode in MODES:
            g=Game(42,True,graphics=mode)
            g.choices=["D"];g.route=Route(42,g.choices);g.mile=f+128
            g.y=g.route.safe(g.wx,11)
            for tick in range(1,100):
                g.tick=tick;g.advance_enemies()
            for e in g.route.enemies:
                if e.habitat:
                    lo,hi,y=e.habitat
                    self.assertTrue(lo<=e.x<=hi and e.y>y)
                    self.assertTrue(all(g.route.clear(x,y) for x,y in g.enemy_cells(e)))
            frame=g.render()
            self.assertIn("~",frame)
            self.assertEqual(len(frame.splitlines()),25)
            self.assertTrue(all(len(line)==80 for line in frame.splitlines()))
            if mode=="ascii":self.assertTrue(frame.isascii())
            if mode=="cp437":frame.encode("cp437")

    def test_branch_recovery_and_contours(self):
        for seed in range(15):
            for history in ("UUUUU","DDDDD","UDUDU","DUDUD"):
                r=Route(seed,history)
                self.assertTrue(all(abs(a-b)<=1 for a,b in zip(r.top,r.top[1:])),(seed,history,"roof"))
                self.assertTrue(all(abs(a-b)<=1 for a,b in zip(r.bottom,r.bottom[1:])),(seed,history,"floor"))
                self.assertTrue(all(b-a>=7 for a,b in zip(r.top,r.bottom)),(seed,history,"gap"))
                for f in FORKS:
                    self.assertTrue(any(r.flat(x) for x in range(f+103,f+114)),(seed,history,f))

    def test_practice_mode(self):
        g=practice_game(42,3,"UD","ascii")
        self.assertTrue(g.practice)
        self.assertEqual(g.choices,["U","D"])
        self.assertEqual(g.wx,FORKS[2]-20)
        self.assertIn("PRACTICE",g.render())
        for _ in range(60):
            target=6
            g.step(["8" if g.y>target else "5"])
            if len(g.choices)==3:break
        self.assertEqual(g.choices,["U","D","U"])
        self.assertFalse(g.finished)

    def test_previous_branch_checkpoint(self):
        with tempfile.TemporaryDirectory() as d:
            with patch("frontier.SAVE",Path(d)/"FRONTIER.DAT"):
                r=Route(42,"D")
                x=next(x for x in range(FORKS[0]+103,FORKS[0]+114) if r.flat(x))
                cp=dict(route_revision=4,seed=42,mile=x-15,x=15,y=r.landing_y(x),choices=["D"])
                write_checkpoint(cp)
                migrated=read_checkpoint()
                self.assertEqual(migrated["route_revision"],ROUTE_REVISION)
                self.assertEqual(migrated["choices"],["D"])
                write_checkpoint(dict(cp,y=cp["y"]-1))
                self.assertIsNone(read_checkpoint())

if __name__=="__main__":unittest.main(verbosity=2)
