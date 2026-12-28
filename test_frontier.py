import unittest
import tempfile
import subprocess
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
        g.mile=next(x for x in range(FIRST_SHELF_START,FIRST_SHELF_END+1) if all(g.route.flat(x+i) for i in range(4)))-g.x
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
            self.assertEqual(set(table),{"ship","damaged","float","cutter","eel","gun","crawler","sentinel","bat","rest_bat","turtle","fish","cruiser"})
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
    def test_speed_percentage_intervals(self):
        self.assertEqual(DEFAULT_SPEED,100)
        for percent,multiplier in ((1,100),(25,4),(50,2),(100,1),(200,.5),(400,.25)):
            self.assertEqual(speed_percent(str(percent)),percent)
            self.assertAlmostEqual(tick_interval(percent),TICK*multiplier)
        self.assertAlmostEqual(tick_interval(),TICK)
        for value in ("0","401","-5","1.5","abc"):
            with self.assertRaises(argparse.ArgumentTypeError):
                speed_percent(value)

    def test_speed_command_line(self):
        cmd=[sys.executable,str(Path(__file__).with_name("frontier.py")),
             "--seed","42","--graphics","ascii","--snapshot","0"]
        baseline=subprocess.run(cmd,capture_output=True,check=True).stdout
        for flag,value in (("-speed","1"),("-speed","50"),("-speed","100"),
                           ("-speed","400"),("--speed","200")):
            result=subprocess.run(cmd+[flag,value],capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(result.stdout,baseline)
        for value in ("0","401","-1","1.5","abc"):
            result=subprocess.run(cmd+["-speed",value],capture_output=True)
            self.assertEqual(result.returncode,2)
            self.assertIn(b"whole number from 1 to 400",result.stderr)
        result=subprocess.run(cmd+["-speed"],capture_output=True)
        self.assertEqual(result.returncode,2)

    def test_four_shot_keys(self):
        self.assertEqual(GUNS, {"w":(1,-1),"s":(1,1),"d":(1,0),"a":(-1,0)})
        for key,direction in GUNS.items():
            g=Game(42)
            g.route.enemies=[]
            g.step([key])
            self.assertEqual(len(g.shots),1,key)
            self.assertEqual((g.shots[0].dx,g.shots[0].curve),direction)
            self.assertEqual(g.shots[0].dy,0)
        for key in ("space","e","c","x","z"):
            g=Game()
            g.route.enemies=[]
            g.step([key])
            self.assertEqual(g.shots,[],key)
        g=Game();g.fire(0,1);self.assertEqual(g.shots,[])
    def combat_tunnel(self,mode="ascii"):
        g=Game(42,graphics=mode)
        g.route.top=[1]*LENGTH;g.route.bottom=[22]*LENGTH
        g.route.islands={};g.route.water={};g.route.enemies=[]
        g.y=11
        return g

    def test_curves_launch_forward_and_change_slope(self):
        curves=[]
        for key,sign in (("w",-1),("s",1)):
            g=self.combat_tunnel()
            y=g.y
            g.step([key])
            b=g.shots[0];self.assertEqual(b.curve,sign)
            self.assertEqual((g.dx,g.dy),(0,0))
            points=[(b.x-g.mile,b.y)]
            for _ in range(5):
                g.step();self.assertIn(b,g.shots)
                points.append((b.x-g.mile,b.y))
            # Even with auto-scroll, the bolt advances forward every tick.
            self.assertTrue(all(q[0]>p[0] for p,q in zip(points,points[1:])))
            self.assertEqual([sign*(yy-y) for _,yy in points],[0,0,1,2,4,6])
            self.assertGreater(len(b.trail),0)
            curves.append(points)
        self.assertEqual([x for x,y in curves[0]],[x for x,y in curves[1]])
        self.assertEqual([y for x,y in curves[0]],[22-y for x,y in curves[1]])

    def test_horizontal_fire_and_chart_key_separation(self):
        for key,dx in (("a",-1),("d",1)):
            g=self.combat_tunnel();g.step([key])
            b=g.shots[0];x,y=b.x,b.y
            self.assertEqual(b.curve,0)
            for _ in range(2):g.step()
            self.assertEqual(b.y,y)
            self.assertGreater((b.x-x)*dx,0)
            self.assertEqual(b.trail,[])
        g=self.combat_tunnel();g.step(["a","8"])
        self.assertFalse(g.map_open)
        self.assertEqual(g.dy,-1)
        self.assertEqual((g.shots[0].dx,g.shots[0].dy),(-1,0))
        g.step(["v"]);self.assertTrue(g.map_open)
        g.step(["a"]);self.assertTrue(g.map_open)
        g.step(["tab"]);self.assertFalse(g.map_open)

    def test_curve_submerged_forward_progress_and_upgrade(self):
        for upgraded in (False,True):
            g=self.combat_tunnel()
            g.route.water={x:-1 for x in range(LENGTH)}
            if upgraded:g.upgrades.add("weapons")
            g.step(["s"])
            b=g.shots[0];initial_x=b.x-g.mile
            for _ in range(4):g.step()
            self.assertIn(b,g.shots)
            self.assertGreater(b.x-g.mile,initial_x)
            self.assertGreater(b.y,g.y)
            self.assertEqual(b.curve,1)

    def test_curve_traces_are_rendered_but_do_not_collide(self):
        for mode in MODES:
            g=self.combat_tunnel(mode)
            g.step(["w"])
            for _ in range(4):g.step()
            b=g.shots[0]
            self.assertTrue(b.trail)
            frame=g.render();self.assertEqual(len(frame.splitlines()),25)
            self.assertTrue(all(len(row)==80 for row in frame.splitlines()))
            if mode=="ascii":self.assertTrue(frame.isascii())
            if mode=="cp437":frame.encode("cp437")
            self.assertIn("." if mode=="ascii" else "·",frame)
            # A hostile object placed on a trace already passed is not hit.
            x,y=b.trail[0]
            e=Enemy(x,y,"bat",1,x);g.route.enemies=[e]
            g.advance_bolts();self.assertTrue(e.alive)

    def test_terrain_impacts_and_expiry(self):
        for direction,wall in (((1,-1),1),((1,1),22)):
            g=self.combat_tunnel()
            g.fire(*direction)
            for _ in range(24):
                g.advance_bolts()
                if g.impacts:break
            self.assertEqual(len(g.impacts),1)
            self.assertEqual(g.impacts[0].y,wall)
            self.assertEqual(g.shots,[])
            self.assertEqual(g.route.top[15],1)
            self.assertEqual(g.route.bottom[15],22)
            for _ in range(8):g.age_impacts()
            self.assertEqual(g.impacts,[])
        # A shot at an immediately adjacent wall also flashes and consumes a shot.
        g=self.combat_tunnel()
        muzzle=g.wx+SHIP_HALF+1
        g.route.islands[muzzle]=(g.y-1,g.y+1)
        g.fire(1,1);self.assertEqual(g.impacts[0].y,g.y)
        self.assertEqual(g.shots,[])
        self.assertGreater(g.next_fire,g.tick)
        # Hostile fire impacts interior rock without opening it.
        g=self.combat_tunnel()
        x=g.wx+12
        g.route.islands={x:(8,14)}
        g.shots=[Bolt(x-2,11,1,0,True)]
        g.advance_bolts()
        self.assertEqual(len(g.impacts),1)
        self.assertEqual(g.route.islands[x],(8,14))

    def test_enemy_death_wreck_and_second_shot(self):
        g=self.combat_tunnel()
        e=Enemy(g.wx+8,g.y-3,"float",2,g.wx+8)
        g.route.enemies=[e];salvage=g.salvage
        g.shots=[Bolt(e.x,e.y+1,0,-1)]
        g.advance_bolts();self.assertTrue(e.alive);self.assertEqual(e.hp,1)
        self.assertEqual(g.wrecks,[])
        g.shots=[Bolt(e.x,e.y+1,0,-1)]
        g.advance_bolts();self.assertFalse(e.alive)
        self.assertEqual(g.salvage,salvage+1)
        self.assertEqual(len(g.wrecks),1)
        w=g.wrecks[0];y=w.y
        g.advance_wrecks();g.advance_wrecks()
        self.assertEqual(w.y,y+1)
        g.shots=[Bolt(w.x,w.y+1,0,-1)]
        g.advance_bolts();self.assertEqual(g.wrecks,[])
        self.assertEqual(g.salvage,salvage+1)
        self.assertGreaterEqual(len(g.impacts),2)

    def test_wreck_collision_fatal_and_shoot_to_survive(self):
        g=self.combat_tunnel();g.wrecks=[Wreck(g.wx,g.y-1,age=1)]
        g.advance_wrecks();self.assertTrue(g.finished)
        self.assertEqual(g.hull,0)
        self.assertIn("wreckage",g.reason)
        g=self.combat_tunnel();g.wrecks=[Wreck(g.wx,g.y-1,age=1)]
        g.shots=[Bolt(g.wx,g.y,0,-1)]
        g.advance_bolts();g.advance_wrecks()
        self.assertFalse(g.finished);self.assertEqual(g.hull,2)
        self.assertFalse(g.wrecks)
        g=self.combat_tunnel();g.wrecks=[Wreck(g.wx,g.y-1,age=1)];g.assist=True
        g.advance_wrecks();self.assertFalse(g.finished)

    def test_wreck_sinks_and_impacts_terrain(self):
        g=self.combat_tunnel()
        g.route.water={x:-1 for x in range(LENGTH)}
        wreck=Wreck(g.wx+10,19);g.wrecks=[wreck]
        g.advance_wrecks();g.advance_wrecks()
        self.assertEqual(wreck.y,19)
        g.advance_wrecks();self.assertEqual(wreck.y,20)
        for _ in range(6):g.advance_wrecks()
        self.assertEqual(g.wrecks,[]);self.assertEqual(len(g.impacts),1)
        self.assertEqual(g.impacts[0].y,22)
        self.assertFalse(g.finished)

    def test_combat_animation_render_and_pause(self):
        from graphics import wreck_frame,impact_frame
        for mode in MODES:
            g=self.combat_tunnel(mode)
            g.wrecks=[Wreck(g.wx+9,g.y-2)]
            g.impacts=[Impact(g.wx+15,g.y+3)]
            self.assertNotEqual(wreck_frame(mode,0),wreck_frame(mode,2))
            self.assertNotEqual(impact_frame(mode,0),impact_frame(mode,2))
            for age in range(8):
                g.wrecks[0].age=age;g.impacts[0].age=age
                frame=g.render()
                self.assertEqual(len(frame.splitlines()),25)
                self.assertTrue(all(len(row)==80 for row in frame.splitlines()))
                if mode=="ascii":self.assertTrue(frame.isascii())
                if mode=="cp437":frame.encode("cp437")
            g.step(["tab"]);g.step(["w","d"])
            self.assertEqual(g.wrecks[0].age,7)
            self.assertEqual(g.impacts[0].age,7)
            g.step(["tab"])
            g.step(["p"]);g.step()
            self.assertEqual(g.wrecks[0].age,7)

    def test_combat_drill_wreck_and_save_isolated(self):
        g=combat_practice(42,"ascii")
        self.assertTrue(g.practice and g.combat_drill)
        # W curves into the target in front and above.
        g.step(["w"])
        for _ in range(5):
            g.step()
            if g.wrecks:break
        self.assertTrue(g.wrecks)
        self.assertEqual(g.mile,0)
        wreck=g.wrecks[0]
        # Sweep D across the falling body's path instead of firing vertically.
        for _ in range(10):
            g.step(["d"])
            if not g.wrecks:break
        self.assertFalse(g.wrecks)
        self.assertLess(wreck.y,g.route.bottom[wreck.x]-1)
        self.assertTrue(any(abs(i.x-wreck.x)<=1 and i.y==wreck.y for i in g.impacts))
        self.assertFalse(g.finished)
        self.assertIsNone(g.new_checkpoint)
        self.assertIn("DRILL",g.render())
        # S curves into the lower target.
        g=combat_practice(42,"ascii");g.step(["s"])
        for _ in range(8):
            g.step()
            if g.wrecks:break
        self.assertTrue(g.wrecks)
        self.assertFalse(g.route.enemies[-1].alive)

    def test_enemy_fire(self):
        from graphics import bolt,FRAMES
        for mode in MODES:
            self.assertEqual(bolt(mode,True,-1,0),"*")
            self.assertTrue(all("*" not in row for frames in FRAMES[mode].values() for frame in frames for row in frame))
            g=Game(42,graphics=mode);g.route.enemies=[]
            g.shots=[Bolt(g.wx+10,g.y,-1,0,True)]
            self.assertIn("*",g.render())
        self.assertEqual(set(SHOOT_PERIOD),{"gun","sentinel","cruiser"})
        for kind in SPRITES:
            if kind in ("ship","damaged"):continue
            g=Game()
            x=g.wx+25
            g.route.enemies=[Enemy(x,g.y,kind,2,x,0)]
            if kind in SHOOT_PERIOD:
                if kind=="cruiser":
                    g.route.water={v:-1 for v in range(LENGTH)}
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
            g.mile=next(x for x in range(FIRST_SHELF_START,FIRST_SHELF_END+1) if all(g.route.flat(x+i) for i in range(5)))-g.x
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
            self.assertTrue(all(r.bottom[x]==H for x in range(44)))
            self.assertFalse(any(r.flat(x) for x in range(44)))
            self.assertTrue(r.fit(g.wx,0))
            self.assertTrue(r.fit(g.wx,H-1))
            frame=g.render().splitlines()
            for y,row in enumerate(frame[:-1]):
                for x,ch in enumerate(row[:42]):
                    self.assertEqual(ch,g.craft()[0][x-13] if y==g.y and 13<=x<18 else " ")
            self.assertTrue(any(ch!=" " for row in frame[:8] for ch in row[66:]))
            self.assertTrue(any(r.flat(x) for x in range(FIRST_SHELF_START,FIRST_SHELF_END+1)))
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
    def test_wider_entrance_and_unchanged_later_terrain(self):
        from terrain import OPEN_FLOOR_UNTIL
        for seed,history in ((1,""),(42,"UDUDU"),(90,"DDDDD")):
            r=Route(seed,history);old=Route(seed,history,legacy_entrance=True)
            self.assertEqual(r.top,old.top)
            self.assertEqual(r.bottom[ENTRANCE_FLOOR_END:],old.bottom[ENTRANCE_FLOOR_END:])
            self.assertEqual(r.islands,old.islands)
            self.assertEqual(r.water,old.water)
            first_ground=next(x for x,y in enumerate(r.bottom) if y<H)
            old_first=next(x for x,y in enumerate(old.bottom) if y<H)
            self.assertEqual(first_ground,OPEN_FLOOR_UNTIL+1)
            self.assertEqual(first_ground-old_first,12)
            self.assertTrue(all(r.bottom[x]>=old.bottom[x] for x in range(44)))
            self.assertEqual(r.bottom[FIRST_SHELF_START:FIRST_SHELF_END+1],[18]*11)
            self.assertTrue(r.flat((FIRST_SHELF_START+FIRST_SHELF_END)//2))
            self.assertTrue(all(abs(a-b)<=1 for a,b in zip(r.bottom,r.bottom[1:])))
            self.assertTrue(all(b-a>=7 for a,b in zip(r.top,r.bottom)))

    def test_opening_checkpoint_migration(self):
        old=Route(42,legacy_entrance=True)
        r=Route(42)
        old_x=40
        self.assertTrue(old.flat(old_x));self.assertFalse(r.flat(old_x))
        with tempfile.TemporaryDirectory() as d:
            with patch("frontier.SAVE",Path(d)/"FRONTIER.DAT"):
                cp=dict(route_revision=7,seed=42,mile=old_x-15,x=15,y=old.landing_y(old_x),
                        choices=[],upgrades=["hull"],salvage=9,stations=[old_x],surveyed=old_x)
                write_checkpoint(cp)
                migrated=read_checkpoint()
                self.assertIsNotNone(migrated)
                g=Game(42,checkpoint=migrated)
                self.assertTrue(g.landed and g.repaired)
                self.assertTrue(FIRST_SHELF_START<=g.wx<=FIRST_SHELF_END)
                self.assertEqual(g.salvage,9);self.assertEqual(g.upgrades,{"hull"})
                self.assertIn(g.wx,g.stations)
                self.assertGreaterEqual(g.surveyed,g.wx)
                # A later save keeps its exact position and only moves its old entrance beacon.
                later=next(v for v in range(120,150) if r.flat(v))
                cp.update(mile=later-15,y=r.landing_y(later),stations=[old_x,later],surveyed=later)
                write_checkpoint(cp);migrated=read_checkpoint()
                self.assertIsNotNone(migrated)
                self.assertEqual(migrated["mile"]+migrated["x"],later)
                self.assertEqual(migrated["surveyed"],later)
                self.assertEqual(len(migrated["stations"]),2)
                self.assertNotIn(old_x,migrated["stations"])
                self.assertTrue(all(r.flat(v) for v in migrated["stations"]))
                # Malformed positions are not relocated.
                write_checkpoint(dict(cp,stations=[10,later]))
                self.assertIsNone(read_checkpoint())
                write_checkpoint(dict(cp,y=cp["y"]-1))
                self.assertIsNone(read_checkpoint())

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
        self.assertGreaterEqual(len(lower.water),250)
        self.assertEqual(upper.biome(f+150),"ROOSTS")
        self.assertEqual(lower.biome(f+150),"UNDERWATER")
        self.assertEqual(lower.water[f],15)
        self.assertTrue(all(lower.water[x]==-1 for x in range(f+92,FORKS[1]-60)))
        self.assertTrue(all(x in lower.water for x in range(f,FORKS[1]-36)))
        self.assertTrue(any(e.kind=="crawler" and f+122<=e.born<FORKS[1]-36 for e in upper.enemies))
        self.assertTrue(any(e.kind=="rest_bat" and f+122<=e.born<FORKS[1]-36 for e in upper.enemies))
        fish=[e for e in lower.enemies if e.habitat]
        self.assertEqual({e.kind for e in fish},{"fish","eel","turtle","cruiser","cutter"})
        self.assertGreater(max(e.x for e in fish)-min(e.x for e in fish),125)
        for e in fish:
            lo,hi,_=e.habitat
            self.assertTrue(lo<=e.x<=hi and lower.immersed(e.x,e.y))
        final=Route(42,"UUUUD")
        self.assertTrue(final.immersed(LENGTH-21,10))
        self.assertTrue(any(e.kind=="cruiser" and e.habitat for e in final.enemies))
        for mode in MODES:
            g=Game(42,True,graphics=mode)
            g.choices=["D"];g.route=Route(42,g.choices);g.mile=f+128
            g.y=g.route.safe(g.wx,11)
            for tick in range(1,100):
                g.tick=tick;g.advance_enemies()
            for e in g.route.enemies:
                if e.habitat and e.born<=g.mile+W and e.x>=g.mile-7:
                    lo,hi,_=e.habitat
                    self.assertTrue(lo<=e.x<=hi and g.route.immersed(e.x,e.y))
            frame=g.render()
            self.assertIn("SUBMERGED",frame)
            self.assertIn("." if mode=="ascii" else "·",frame)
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

    def test_service_menu_and_purchase(self):
        g=service_practice(42,"ascii")
        self.assertTrue(g.landed)
        self.assertIn("M:Service",g.render())
        self.assertFalse(g.menu_open)
        self.assertFalse(g.purchase("1"))
        g.step(["m","r"])
        self.assertTrue(g.menu_open)
        self.assertTrue(g.repaired)
        self.assertEqual(g.salvage,4)
        self.assertIn("FIELD SERVICE",g.render())
        for mode in MODES:
            g.graphics=mode
            frame=g.render()
            self.assertTrue(frame.isascii())
            self.assertEqual(len(frame.splitlines()),25)
            self.assertTrue(all(len(line)==80 for line in frame.splitlines()))
            for item in UPGRADES.values():self.assertIn(item.name,frame)
        g.step(["1"])
        self.assertEqual(g.max_hull,3)
        self.assertEqual(g.hull,3)
        self.assertEqual(g.salvage,0)
        self.assertFalse(g.purchase("1"))
        self.assertFalse(g.purchase("2"))
        g.step(["t"]);self.assertTrue(g.landed)
        g.step(["esc"]);self.assertFalse(g.menu_open);self.assertFalse(g.quit)
        g.step(["t"]);self.assertFalse(g.landed);self.assertFalse(g.gear)
        g.step(["m"]);self.assertFalse(g.menu_open)

    def test_all_upgrades_and_save(self):
        g=service_practice(42)
        g.practice=False
        g.step(["m","r"])
        g.salvage=30
        for k in UPGRADES:
            self.assertTrue(g.purchase(k))
        self.assertEqual(g.salvage,30-sum(u.cost for u in UPGRADES.values()))
        cp=g.new_checkpoint
        self.assertEqual(set(cp["upgrades"]),UPGRADE_KEYS)
        with tempfile.TemporaryDirectory() as d:
            with patch("frontier.SAVE",Path(d)/"FRONTIER.DAT"):
                write_checkpoint(cp)
                saved=read_checkpoint()
                self.assertIsNotNone(saved)
                resumed=Game(42,checkpoint=saved)
                self.assertTrue(resumed.landed)
                self.assertEqual(resumed.upgrades,UPGRADE_KEYS)
                self.assertEqual(resumed.max_hull,3)
                self.assertEqual(resumed.hull,3)
                self.assertEqual(resumed.salvage,g.salvage)
                self.assertEqual(resumed.service_bands,g.service_bands)
                resumed.step(["m","r"])
                self.assertEqual(resumed.salvage,g.salvage)
                write_checkpoint(dict(cp,salvage=-1))
                self.assertIsNone(read_checkpoint())

    def test_service_struts_and_damage(self):
        g=service_practice(42)
        g.upgrades.add("gear")
        for _ in range(7):g.step()
        self.assertFalse(g.repaired)
        g.step()
        self.assertTrue(g.repaired)
        self.assertEqual(g.hull,2)
        g.upgrades.add("hull");g.hull=3;g.landed=False
        g.damage("first hit");self.assertEqual(g.hull,2)
        g.cooldown=0;g.damage("second hit");self.assertEqual(g.hull,1)
        self.assertEqual(g.dy,1)

    def wet_game(self):
        g=Game(42,True)
        g.choices=["D"];g.route=Route(42,g.choices)
        g.mile=FORKS[0]+120;g.y=g.route.safe(g.wx,11)
        g.route.enemies=[]
        self.assertTrue(g.submerged)
        return g

    def test_underwater_drag_and_weapon_upgrade(self):
        g=self.wet_game()
        g.tick=4;m=g.mile
        g.step(["5"]);self.assertEqual(g.mile,m)
        g.upgrades.add("drive");g.tick=9
        g.step(["5"]);self.assertEqual(g.mile,m+1)
        # Use a clear test tunnel to isolate projectile speed.
        g.route.top=[0]*LENGTH;g.route.bottom=[23]*LENGTH
        g.route.water={x:-1 for x in range(LENGTH)}
        g.route.islands={}
        b=Bolt(g.wx+4,11,1,0)
        g.shots=[b];start=b.x
        g.advance_bolts();self.assertEqual(b.x,start+1)
        g.upgrades.add("weapons")
        g.advance_bolts();self.assertEqual(b.x,start+3)
        g.shots=[];g.y=11;g.next_fire=0
        g.fire(1,0);self.assertEqual(g.next_fire,g.tick+2)

    def test_salvage_rewards_and_no_repeat(self):
        g=Game()
        e=Enemy(g.wx+8,g.y,"bat",1,g.wx+8,0)
        g.route.enemies=[e]
        before=g.salvage
        g.shots=[Bolt(e.x-2,e.y,1,0)]
        g.advance_bolts()
        self.assertFalse(e.alive)
        self.assertEqual(g.salvage,before+1)
        g.award_enemy(e)
        self.assertEqual(g.salvage,before+1)
        self.assertIn(g.enemy_id(e),g.claimed)

    def test_submerged_service_and_scanner(self):
        g=self.wet_game()
        x=next(x for x in range(FORKS[0]+103,FORKS[0]+114) if g.route.flat(x))
        g.mile=x-g.x
        g.auto_menu=True
        g.land()
        self.assertTrue(g.submerged)
        self.assertTrue(g.menu_open)
        self.assertIn("SUBMERGED SERVICE",g.render())
        g.step(["r"]);g.step(["m"])
        self.assertIn("M:Service",g.render())
        g.upgrades.add("scanner")
        g.step(["t"])
        self.assertIn("Ledge:",g.render())

    def test_real_secret_shots_and_cache_traversal(self):
        for side in ("U","D"):
            g=secret_practice(42,side,"ascii")
            g.route.enemies=[]
            site=g.route.secret_sites[side]
            self.assertIn("FISSURE",g.render())
            self.assertFalse(g.route.opened)
            self.assertFalse(g.route.fit(site.cache_x,site.cache_y))
            for _ in range(60):
                g.step(["5",site.shot.lower()])
                if g.route.opened or g.finished:break
            self.assertFalse(g.finished)
            self.assertIn(site.key,g.route.opened)
            self.assertTrue(g.route.fit(site.cache_x,site.cache_y))
            # Plan a normal-speed steering path through the real tunnel,
            # allowing for underwater scrolling drag but not assist mode.
            x,tick=g.wx,g.tick
            paths={g.y:()}
            for _ in range(250):
                tick+=1
                if not (side=="D" and tick%5==0):x+=1
                possible={}
                for y,path in paths.items():
                    for dy in (-1,0,1) if tick%2==0 else (0,):
                        yy=y+dy
                        if not g.route.fit(x,yy):continue
                        if dy>0 and g.route.flat(x) and yy>=g.route.landing_y(x) and y<=g.route.landing_y(x):continue
                        if x==site.cache_x and yy!=site.cache_y:continue
                        possible.setdefault(yy,path+("8" if dy<0 else "2" if dy>0 else "5",))
                paths=possible
                self.assertTrue(paths,(side,x))
                if x>site.end+3:break
            start=g.salvage
            for key in next(iter(paths.values())):
                g.step([key])
                self.assertFalse(g.finished,(side,g.wx,g.y,g.reason))
            self.assertGreater(g.wx,site.end)
            self.assertIn(site.key,g.collected_secrets)
            self.assertEqual(g.salvage,start+CACHE_SALVAGE)
            g.collect_cache();self.assertEqual(g.salvage,start+CACHE_SALVAGE)

    def test_open_secret_paths_all_histories(self):
        import itertools
        for seed in (1,42,90):
            for choices in itertools.product("UD",repeat=len(FORKS)):
                r=Route(seed,choices)
                for key in r.secret_sites:self.assertTrue(r.unlock(key))
                self.assertTrue(all(abs(a-b)<=1 for a,b in zip(r.top,r.top[1:])),(seed,choices,"top"))
                self.assertTrue(all(abs(a-b)<=1 for a,b in zip(r.bottom,r.bottom[1:])),(seed,choices,"floor"))
                caches={site.cache_x:site.cache_y for site in r.secret_sites.values()}
                possible={11}
                for x in range(16,LENGTH-SHIP_HALF-1):
                    if (x-15)%2==0:possible={y+dy for y in possible for dy in (-1,0,1)}
                    possible={y for y in possible if r.fit(x,y)}
                    if x in FORKS:
                        c=choices[FORKS.index(x)]
                        possible={y for y in possible if y<=UPPER_MAX} if c=="U" else {y for y in possible if y>=LOWER_MIN}
                    if x in caches:possible &= {caches[x]}
                    self.assertTrue(possible,(seed,choices,x))

    def test_chart_pauses_and_terrain_view(self):
        g=Game(42)
        g.step(["tab"])
        self.assertTrue(g.map_open)
        frozen=g.tick,g.mile,g.y
        g.step(["d","8"])
        self.assertEqual((g.tick,g.mile,g.y),frozen)
        self.assertFalse(g.shots)
        for mode in MODES:
            g.graphics=mode
            frame=g.render()
            self.assertIn("EXPEDITION CHART",frame)
            self.assertEqual(len(frame.splitlines()),25)
            self.assertTrue(all(len(line)==80 for line in frame.splitlines()))
            self.assertTrue(frame.isascii())
        g.step(["enter"])
        self.assertIn("fully serviced",g.chart_message)
        g.step(["l"])
        self.assertEqual(g.chart_page,"terrain")
        frame=g.render()
        self.assertIn("TERRAIN SURVEY",frame)
        self.assertIn(".",frame)
        self.assertEqual(len(frame.splitlines()),25)
        self.assertTrue(all(len(line)==80 for line in frame.splitlines()))
        g.step(["right"])
        self.assertEqual(g.chart_sector,0) # cannot scroll into unexplored sectors
        g.step(["esc"])
        self.assertFalse(g.map_open);self.assertFalse(g.quit)
        g.step()
        self.assertGreater(g.tick,frozen[0])

    def test_revisit_preserves_world_and_checkpoint(self):
        g=chart_preview(42,"ascii")
        g.practice=False
        g.upgrades.add("hull");g.hull=3
        first,last=min(g.stations),max(g.stations)
        self.assertEqual(g.wx,last)
        surveyed=g.surveyed
        g.step(["up","up","enter"])
        self.assertEqual(g.wx,first)
        self.assertEqual(g.choices,["U","D"])
        self.assertEqual(g.surveyed,surveyed)
        self.assertIn("U",g.route.opened)
        self.assertIn("U",g.collected_secrets)
        self.assertTrue(g.landed and g.repaired)
        self.assertEqual(g.hull,3)
        with tempfile.TemporaryDirectory() as d:
            with patch("frontier.SAVE",Path(d)/"FRONTIER.DAT"):
                write_checkpoint(g.new_checkpoint)
                cp=read_checkpoint()
                self.assertIsNotNone(cp)
                saved=Game(42,checkpoint=cp,graphics="ascii")
                self.assertEqual(saved.wx,first)
                self.assertEqual(saved.choices,g.choices)
                self.assertEqual(saved.stations,g.stations)
                self.assertEqual(saved.surveyed,surveyed)
                self.assertEqual(saved.route.opened,{"U"})
                self.assertEqual(saved.collected_secrets,{"U"})
                self.assertEqual(saved.upgrades,{"hull"})
                saved.step(["tab"])
                saved.step(["down","down","enter"])
                self.assertEqual(saved.wx,last)
                self.assertEqual(saved.salvage,g.salvage)
                write_checkpoint(dict(cp,collected_secrets=["D"]))
                self.assertIsNone(read_checkpoint())

    def test_beacon_survey_save_and_migration(self):
        g=service_practice(42)
        g.step(["m","r"])
        self.assertIn(g.wx,g.stations)
        self.assertEqual(g.new_checkpoint["surveyed"],g.wx)
        self.assertIn(g.wx,g.new_checkpoint["stations"])
        with tempfile.TemporaryDirectory() as d:
            with patch("frontier.SAVE",Path(d)/"FRONTIER.DAT"):
                legacy=dict(route_revision=6,seed=g.seed,mile=g.mile,x=g.x,y=g.y,choices=[])
                write_checkpoint(legacy)
                cp=read_checkpoint()
                self.assertIsNotNone(cp)
                self.assertEqual(cp["route_revision"],ROUTE_REVISION)
                self.assertEqual(cp["stations"],[g.wx])
                self.assertEqual(cp["surveyed"],g.wx)

if __name__=="__main__":unittest.main(verbosity=2)
