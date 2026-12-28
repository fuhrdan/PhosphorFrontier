# PHOSPHOR FRONTIER v0.9.4 — Wider Approach

An original scrolling cavern expedition with literal character-cell art. No
custom font, image sprites, private-use code points, browser, graphics window,
or dependencies outside the Python standard library.

## Run on Windows

Unzip, open the folder in Windows Terminal (PowerShell or Command Prompt), and
run `PLAY.cmd` (in PowerShell: `.\PLAY.cmd`). Or run
`py -3 frontier.py`. Python 3.9+ and an ANSI/Unicode-capable console are required.
Choose a normal fixed-width terminal font and at least 80 columns by 25 rows.
Green is optional; by default the game uses the console's existing colors.

```
PLAY.cmd --graphics unicode
PLAY.cmd --graphics cp437
PLAY.cmd --graphics ascii
PLAY.cmd --palette amber
PLAY.cmd --palette green
PLAY.cmd --seed 42
PLAY.cmd --assist
PLAY.cmd --demo --seed 42
```

Use Unicode mode for standard block, box and triangle characters (the approved
three-character bat is ◢●◣). CP437 mode uses characters that encode in IBM PC
code page 437. Strict ASCII uses only seven-bit ASCII, including punctuation.
These are all printed as regular text and require no font installation.
Graphics rendering varies with the console font, particularly geometric
symbols. This is a modern terminal program, not a DOS executable.

## Game speed (optional)

Use `-speed PERCENT` with a whole number from 1 through 400. The default
is 100 (unchanged normal speed). For example:

```cmd
PLAY.cmd -speed 50
PLAY.cmd -speed 100
PLAY.cmd -speed 200
PLAY.cmd -speed 400
PLAY.cmd --practice-shots --palette green -speed 25
```

50 means half speed; 200 means double speed. 1 means 1% speed (roughly
11.9 seconds per simulation tick). The speed affects the full gameplay
clock, including scrolling, movement, firing, enemies, wreckage, explosions,
and repair timing. Physics and route generation are unchanged. Quit, pause,
and chart controls are polled separately so they remain responsive, even at
very low speeds. The `--speed` spelling is accepted too. The selected speed
is a launch-time setting and is not written into saved games. Actual maximum
speed can be limited by the terminal's rendering performance.

## Controls

Num Lock on: 7/8/9 move up-left/up/up-right, 4/5/6 left/level/right,
1/2/3 down-left/down/down-right. Arrow keys also set persistent directions.
The world scrolls automatically, 20% more slowly than v0.5.0.
Only WASD fires. W launches forward and curves upward; S launches forward
and curves downward. A and D fire straight left and right. These keys never
steer. Curved shots have a short, harmless trace, and they continue traveling
forward while the cave scrolls. No option is needed to enable the curves.
Only sentries, sea cruisers, and the final sentinel shoot; all hostile shots use *.
P pauses; Q/Esc goes back to the title. V or Tab opens the chart (Esc closes the chart).

The craft starts with two hull points. At one remaining point, descent is forced; steer toward
a short flat ledge. The two landing legs appear only when touchdown has successfully occurred;
they never extend while descending and retract on takeoff. Both feet must fit on level terrain and the
five-cell scout body must clear neighboring slopes. Losing all hull points or striking terrain
ends the run. The world stops scrolling while landed; after about
two seconds the ship repairs itself and records a checkpoint in FRONTIER.DAT.
Press M for field service while landed, or T to take off when ready.
Choose R at the
title screen to resume a serviced landing; N selects a new seed. Assist mode
is optional and prevents damage. Demo and all practice modes never write checkpoints.

**Save compatibility:** v0.9.4 retains the complete route history even when
returning to an earlier beacon, plus the explored distance, recorded beacons,
opened and sighted secret passages, recovered caches, salvage and upgrades.
v0.8.0 and eligible older saves migrate only if their saved landing coordinates
still form a valid shelf. Their initial chart contains the current serviced
landing and prior route choices. For v0.9.4, a verified old entrance landing or beacon affected by the
wider approach migrates to a safe replacement shelf. The later expedition,
upgrades and salvage remain intact. Other invalid landings are rejected. Copy FRONTIER.DAT
into the new version folder if you want to try resuming.

## What's new in v0.9.4 — Wider Approach

- The opening remains fully open below the ship for 12 more terrain columns
  (60m farther into the expedition).
- The first incline now rises one row per three columns rather than one
  row per column; the first short recovery shelf sits farther ahead.
- The original ceiling profile remains unchanged, and the floor rejoins
  the original fixed terrain at world column 86. Tight caves, forks,
  underwater areas, enemies, weapons and speed settings are unchanged
  outside the opening.
- The first verified pre-v0.9.4 landing beacon migrates to a safe replacement
  shelf when necessary. Later valid checkpoint positions are preserved.
- Practice service and preview charts use the relocated first shelf.

Compare the actual terminal snapshots:

```cmd
PLAY.cmd --seed 42 --snapshot 0
PLAY.cmd --seed 42 --snapshot 22
PLAY.cmd --seed 42 --palette green -speed 50
```

## What's new in v0.9.2 — Curved Fire

Corrects the v0.9.1 W/S trajectories following playtester feedback. Each
shot starts horizontally at the scout's nose, then bends more steeply upward
(W) or downward (S) as it travels. Neither waveform is a fixed diagonal or
a vertical ray. A short trail shows the changing flight path. The previous
--angled-fire flag is accepted for compatibility but is no longer necessary.
Curves remain visible during normal scrolling and underwater. The pulse
stabilizer still restores full fire rate / underwater projectile speed.
All terrain collision, enemy death, wreckage and explosion behavior remains
in place. No route geometry or checkpoint format changed.

```cmd
PLAY.cmd --seed 42 --practice-shots --palette green
PLAY.cmd --seed 42 --practice-combat --palette green
```

The first command opens an empty stationary chamber to see the full curves
all the way to the ceiling and floor; the second has combat targets.
Both are isolated from expedition saves. Hold W or S to send a stream
along the selected curved trajectory. The actual expedition still scrolls.

## Combat features retained from v0.9.1 — Fire & Wreckage

### Combat design and implementation

The supplied phone recording shows a scrolling character-cell cavern and
clearly visible rising/falling streams of shots (for example around 15 and
30 seconds), with the forward angle visible in the latter. This iteration
uses the existing original PF terrain, enemies and art, not the reference
game's assets or level data.

1. **Separate flight and guns:** WASD handles four firing directions only;
   arrow keys and the number pad continue to steer, and 5 levels the craft.
   W/S bolts launch forward and progressively curve (v0.9.2).
   A/D are always horizontal.
   The chart moved from A to Tab/V, including the service and map screens.
2. **Enemy destruction:** a lethal hit awards salvage once and converts
   regular enemies into an animated, tumbling three-cell wreck. Armored
   targets still require their existing number of hits. The final sentinel
   retains its existing completion rule.
3. **Hazardous wreckage:** a wreck falls and can destroy the scout on contact
   even with a full or reinforced hull. Shoot it once more to break it up,
   or maneuver around it. Wrecks sink more slowly in flooded passages, and
   disintegrate on terrain contact. Assist mode remains invulnerable.
4. **Terrain impacts:** bolts striking floor, roof, or interior rock display
   a short, expanding and fading character-cell burst. An adjacent blocked
   muzzle also produces a burst. Normal rock is not carved away, except for
   the existing marked fissures opened by player fire. The bursts themselves
   are harmless; only the actual wrecks, enemies and weapons are hazardous.
5. **Integration and validation:** preserve branch progression, swimming
   enemies, landing controls, service upgrades, maps, cache recovery and
   existing saves. Transient wrecks and flashes clear on beacon revisits or
   loading a checkpoint. New effect glyphs support all three graphics modes.

### Try the new mechanics

```cmd
PLAY.cmd --seed 42 --practice-combat --palette green
PLAY.cmd --seed 42 --practice-shots --palette green
PLAY.cmd --seed 42 --palette green
```

The combat drill starts in a stationary test chamber and waits for your first
movement or shot. From the starting position press W to kill the jelly
ahead and above the craft, then fire D repeatedly to intercept its wreck
as it falls across the flight line. Press S to attack the lower target.
W/S in the empty shots chamber also demonstrate ceiling and floor impacts.
A and D fire at lateral targets. The chamber does not scroll; the real expedition still
does. Practice does not write saves. `PREVIEW-COMBAT.txt` contains genuine
terminal frames captured from the drill at consecutive stages.

## v0.9.0 features retained — The Lost Passages

### Expedition chart

Press **V or Tab**, from flight or the landing service panel, to open the
expedition chart. Flight and service time stop while it is open. The overview
shows high-water survey progress, position, the five committed route choices,
discovered fissures, opened tunnels, recovered caches and landing beacons.
Press **L** to switch to the actual terrain survey, with deployed contour
geometry, beacons, water and discovered hidden passages. Left/Right browses
surveyed 1,500m sectors. Uncharted terrain is hidden. Press V, Tab or Esc to close.

### Secret connecting passages

Four optional side tunnels are generated in the first four chosen sectors.
The fifth sector retains the original final sentinel approach. The upper
routes have sealed ceiling fissures; lower routes have sealed underwater
trenches. Look for the **:** markers on the rock contour and the HUD prompt.

- W fires forward and curves upward into a ceiling fissure.
- S fires forward and curves downward into a trench fissure.
- After opening the rock, steer into the hidden lane and level out. The main
  corridor remains passable if you prefer to continue without exploring.
- The $ cache is an actual pickup. Fly directly through its row to collect
  4 salvage. Continue through the rejoining passage (do not stay in the
  bypass lane once the dividing ridge ends).
- The terrain scanner detects fissures at twice the default distance.
- Openings and caches are saved at the next serviced landing. Caches are
  recoverable once per expedition; revisiting does not grant extra salvage.

### Persistent revisits

Each completed landing service records a beacon. From a fully serviced,
landed craft, open the chart's overview, select a beacon with Up/Down or
J/K and press Enter to revisit it. This returns to an already visited site,
never advances to an unknown region, and retains the full route history,
salvage, upgrades, opened tunnels and recovered caches. Defeated enemies
with claimed rewards remain defeated; surviving enemies may reset their
patrol positions on revisiting. Route choices stay committed (revisiting
does not let you select an alternate branch in the same expedition).

### Immediate playtest shortcuts

```cmd
PLAY.cmd --seed 42 --practice-secret U --palette green
PLAY.cmd --seed 42 --practice-secret D --palette green
PLAY.cmd --seed 42 --practice-chart --palette green
PLAY.cmd --seed 42 --chart-preview
PLAY.cmd --seed 42 --terrain-preview
```

The secret practice starts just before a sealed passage. Press W or S
repeatedly while keeping the ship level as you approach the marked fissure until the wall opens, then steer
into the upper or lower side lane. Add --assist if desired.
Chart practice starts at a serviced beacon with an example surveyed route,
including a discovered cache and three recorded beacons; it is not your
actual saved expedition. All practice modes are isolated from real saves.
The preview options print the actual terminal buffers without starting play.

## v0.8.0 historical changes — Into the Deep

### Sustained underwater routes

Choose DOWN at a 1,500m junction and enter the visible waterline below the
divider. The camera follows the sub into a continuous flooded passage extending
roughly 1,300 meters to the next junction approach. The surface rises out of
view during the dive; bubbles and the SUBMERGED HUD remain visible below it.
The craft can navigate and land on underwater rock shelves. Ordinary lower
segments return toward the next junction; choosing DOWN at the final junction
keeps the final chamber underwater.

The underwater passage has multiple separate hostile patrol areas: a turtle
near the descent, predatory fish and eels in the deep tunnel, a sea cruiser
that fires occasional shots, and a hunting ray. Each patrol stays in its
water territory. Fish and rays pursue nearby submerged ships. Baseline
underwater motion has 20% scrolling drag and player bolts travel one cell per
tick rather than two. Steering and touchdown rules remain familiar.

### Field service and upgrades

The landing HUD displays M:Service and, after repair, T:Take off.
Press M to open the ship schematic and system overview. Press M or ESC to
close it. Repairs continue automatically while the menu is open; R completes
hull repairs immediately for free. T is only active after closing the menu.
To open the service display automatically at every landing, launch with
--auto-menu. No menu or upgrades are accessible in flight.

| Key | Upgrade | Salvage | Effect |
|---|---|---:|---|
| 1 | Reinforced hull | 4 | Maximum hull rises from 2 to 3 |
| 2 | Hydro drive | 3 | Removes underwater scrolling drag |
| 3 | Pulse stabilizer | 4 | Shortens shot cooldown and restores submerged bolt speed |
| 4 | Service struts | 3 | Automatic repair time drops from 15 to 8 ticks |
| 5 | Terrain scanner | 2 | HUD locates landing ledges and detects fissures earlier |

Start with 3 salvage. Shooting an enemy yields 1 salvage (2 for armored or
armed enemies). The first serviced landing in each 500m sector earns another
salvage; re-servicing the same sector does not give extra rewards. An upgrade
is installed once. Purchases and repairs become part of the serviced landing
checkpoint; purchases during an unfinished repair are saved when that repair
completes. No real currency is involved.

### Immediate playtest shortcuts

```cmd
PLAY.cmd --seed 42 --practice-fork 1 --palette green
PLAY.cmd --seed 42 --practice-service --palette green
PLAY.cmd --seed 42 --practice-service --auto-menu
PLAY.cmd --seed 42 --service-preview
PLAY.cmd --seed 42 --snapshot 448 --route D
```

Practice-service starts landed and damaged on an early ledge, with regular
salvage and repair rules. All practice modes skip reading and writing the
saved expedition. The --service-preview option prints the actual service
panel without starting the game.

## v0.7.1 historical changes — Roosts and Flooded Caverns

- More natural craggy fork contours, a readable outlined rock divider, and
  identical geometry near the pilot before and after committing to a branch.
  The far end of the selected corridor is generated on commitment.
- The upper branch introduces bat roosts and predictable spider encounters.
  Bats scatter from nearby player gunfire instead of always chasing the scout.
- The lower branch contains a visible flooded basin with fish, eels and
  turtles that patrol beneath the waterline and reverse at the pool's edges.
  (Replaced by sustained dives and underwater drag in v0.8.0.)
- Spiders hang still, give a short animated warning, descend on silk, wait
  near the floor, and climb back once the scout passes. Silk remains visual.
- A guaranteed short recovery shelf follows every chosen junction, with
  immediate approaches kept largely clear of enemies. Landing gear still
  appears only at touchdown.
- The HUD includes the chosen environment (ROOSTS or FLOODED), fork distance,
  and the route history. Steer into a lane, then press 5 to level out.

### Practice a fork immediately

```cmd
PLAY.cmd --seed 42 --practice-fork 1 --palette green
PLAY.cmd --seed 42 --practice-fork 3 --route UD
```

Practice launches directly 100m before junction 1-5, using the chosen earlier
U/D history (missing earlier choices default to U). It has the same controls and
hazards as the normal expedition; ESC exits. Add --assist if desired. Practice
never reads or overwrites your saved expedition.

### Review real terminal buffers

```cmd
PLAY.cmd --seed 42 --snapshot 285
PLAY.cmd --seed 42 --snapshot 338 --route U
PLAY.cmd --seed 42 --snapshot 338 --route D
PLAY.cmd --seed 42 --snapshot 428 --route U
PLAY.cmd --seed 42 --snapshot 448 --route D
```

PREVIEW-FORK*.txt, PREVIEW-ROOSTS.txt, PREVIEW-FLOODED.txt and
PREVIEW-SERVICE.txt contain the actual
character-cell buffers from this build. No simulated artwork is used.

## What's new in v0.7.0 — The Forked Deep

- Fly into a physical upper or lower cave tunnel at each 1,500-meter junction.
  The five gates are at 1,500, 3,000, 4,500, 6,000, and 7,500m. Distance
  is measured from the starting scout at five meters per world column.
- If the scout reaches a junction in the center, scrolling pauses at the
  exact gate while vertical controls remain live. Fly up or down to commit.
  There is no menu and no teleport. After commitment, the unchosen tunnel
  closes while the selected passage continues. The complete route history
  influences terrain and enemy placements. Upper branches favor air creatures;
  lower branches favor aquatic creatures. These are tendencies, not mandatory
  enemy or water boundaries.
- The HUD shows distance in meters, the branch history (U/D), and the next fork.
  Five junctions create 32 possible route histories for each starting seed.
- Ceiling spiders hang motionless, descend on a visible silk line when the
  scout approaches, wait near the floor, and climb back after it passes.
  The silk is visual; the spider itself is the contact hazard.
- Landing gear appears on successful touchdown only. Two-hit hull, repair,
  launch controls, graphics modes and flight speed are retained.

Try these actual terminal snapshots (no graphical mock-ups):
```
PLAY.cmd --seed 42 --snapshot 285
PLAY.cmd --seed 42 --snapshot 306 --route U
PLAY.cmd --seed 42 --snapshot 306 --route D
```
Snapshots take scroll-column positions rather than meters. The route option
selects branch history for snapshots only; live flight always chooses by steering.
The included PREVIEW-FORK*.txt files contain the real terminal frame buffers.

## Expedition

An 80×25 terminal grid with connected contour terrain, original fixed passages
alternating with seeded random sections. Short, steep floor contours give way
to occasional landing shelves, and descending ceilings form tight cave passages.
Landable ledges remain deliberately sparse; their frequency varies with the
seed and the chosen path. Most tight passages retain several usable rows across
the scout's width. The expedition includes variations of flying/swimming enemies,
resting bats that wake, ceiling crawlers, ground sentries, and a final sentinel.
All sprites and levels are original. No original YWING game assets or data are
distributed. The one-row scout and literal character sprites replace the
custom-font experiment from v0.4.

## What's new in v0.6.1

- Open surface approach: start in blank sky with no overhead roof.
- Ground rises from below the screen to a short first landing ledge.
- The overhead cavern contour arrives near the right edge of the opening.
- The first enemies are farther away from the starting ship.
- Later terrain, speed, graphics, and controls are unchanged from v0.6.0.

## What's new in v0.6.0

- Craggy floor and ceiling terrain, with shorter runs and less flat ground.
- Deliberate constrictions in fixed sections and seeded random overhangs.
- Two visible landing legs and shorter legal ledges (deployment was refined to touchdown-only in v0.7.0).
- Terrain-only reachability checks across 100 route seeds.
- The previous flight speed, four firing directions and two-hit hull remain unchanged.

See REFERENCE-NOTES.md for the design observations from the original Heathkit game.

## Review actual graphics

Run `py -3 gallery.py`, `py -3 gallery.py --graphics cp437` or
`py -3 frontier.py --snapshot 0 --seed 42` to review text without playing.
The optional Pillow preview script generates a visual snapshot of the actual
game buffer using a conventional monospace font; Pillow isn't needed to play.

## Test

`py -3 -m unittest -v`

Automated tests cover all three graphics modes, one-row ship geometry, the
approved bat frames, four-key firing, visible enemy shots, waking behavior, fixed and generated terrain, damage,
landing, visible gear, repair and checkpoint, exact-size buffers, 100-seed
terrain reachability, every one of the 32 possible branch histories on three seeds, dropping spiders,
branch checkpoint restoration, assisted missions, complete spider lifecycle,
bat scatter, water-bound patrols, 60 additional seeded route profiles with
recovery shelves, old save migration and practice mode. v0.8.0 also tests sustained submerged
routes, full service menu flow, upgrade effects, salvage rewards and
checkpoint persistence. v0.9.0 additionally tests live steering and firing
through both secret passages, all 32 branch histories with opened side tunnels
and cache collection, map freeze and terrain views, legacy checkpoint
migration, and persistent beacon revisits.
v0.9.2 tests the progressive turn, forward travel during scrolling, symmetric
curves, submerged firing, non-colliding traces, chart key separation,
adjacent and normal-distance impacts, hostile impacts, wreck animation,
fatal debris collision, second-shot survival, submerged sinking, pause
behavior, all three graphics modes, and the isolated combat drill.
v0.9.3 adds range, default, tick interval and actual command-line parsing tests.
v0.9.4 tests the later and gentler entrance rise, unchanged downstream
terrain, legal replacement shelf, and validated checkpoint migration.
See TEST-RESULTS.txt for the actual full regression output.
The separate POSIX smoke script (python smoke_terminal.py) verified real
terminal W/S input, second-hit clearing, V/Tab chart controls, the empty
trajectory chamber, measured timing at 50%, 100%, 200% and 400%,
responsive pause/quit at 1%, and unchanged save files. Its result is in
TERMINAL-SMOKE.txt.
Windows interactive play has not yet been tested in this environment.
