# PHOSPHOR FRONTIER v0.7.1 — Native Terminal Edition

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

## Controls

Num Lock on: 7/8/9 move up-left/up/up-right, 4/5/6 left/level/right,
1/2/3 down-left/down/down-right. Arrow keys also set persistent directions.
The world scrolls automatically, 20% more slowly than v0.5.0.
Only four keys fire: S backward, D forward, E up-right, C down-right.
Only sentries and the final sentinel shoot; all hostile shots use *.
P pauses; Q/Esc goes back to the title.

The craft has two hits. First hit damages it and forces descent; steer toward
a short flat ledge. The two landing legs appear only when touchdown has successfully occurred;
they never extend while descending and retract on takeoff. Both feet must fit on level terrain and the
five-cell scout body must clear neighboring slopes. Second hit or terrain
collision ends the run. The world stops scrolling while landed; after about
two seconds the ship repairs itself and records a checkpoint in FRONTIER.DAT.
Press T to take off. Choose R at the
title screen to resume a serviced landing; N selects a new seed. Assist mode
is optional and prevents damage. Demo and practice-fork modes never write checkpoints.

**Save compatibility:** v0.7.1 preserves the U/D route history. A v0.7.0
checkpoint migrates only if its saved landing position is still safe and flat
in the new terrain. The game does not silently relocate the ship or change a
route choice. If Resume is unavailable, start a new expedition. Older v0.6.1
checkpoints remain eligible before the first changed junction approach;
v0.6.0 checkpoints must additionally be past the altered entrance.

## What's new in v0.7.1 — Roosts and Flooded Caverns

- More natural craggy fork contours, a readable outlined rock divider, and
  identical geometry near the pilot before and after committing to a branch.
  The far end of the selected corridor is generated on commitment.
- The upper branch introduces bat roosts and predictable spider encounters.
  Bats scatter from nearby player gunfire instead of always chasing the scout.
- The lower branch contains a visible flooded basin with fish, eels and
  turtles that patrol beneath the waterline and reverse at the pool's edges.
  Water is passable: flight, firing and repair rules are unchanged.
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

PREVIEW-FORK*.txt, PREVIEW-ROOSTS.txt and PREVIEW-FLOODED.txt contain the actual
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
recovery shelves, old save migration and practice mode.
This release passed automated simulation, terminal snapshots and an interactive
Linux pseudo-terminal smoke test.
Windows interactive play has not yet been tested in this environment.
