# PHOSPHOR FRONTIER v0.6.1 — Native Terminal Edition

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
a short flat ledge. The two landing legs automatically extend during the final
descent and retract on takeoff. Both feet must fit on level terrain and the
five-cell scout body must clear neighboring slopes. Second hit or terrain
collision ends the run. The world stops scrolling while landed; after about
two seconds the ship repairs itself and records a checkpoint in FRONTIER.DAT.
Press T to take off. Choose R at the
title screen to resume a serviced landing; N selects a new seed. Assist mode
is optional and prevents damage. The demo never writes checkpoints.

**Save compatibility:** v0.6.1 changes the first 70 columns of the route.
Checkpoints from v0.6.0 beyond the entrance remain compatible if the saved
landing site is still valid. Earlier checkpoints and old entrance saves are
ignored rather than resumed at an unsafe location.

## Expedition

An 80×25 terminal grid with connected contour terrain, original fixed passages
alternating with seeded random sections. Short, steep floor contours give way
to occasional landing shelves, and descending ceilings form tight cave passages.
For seed 42, about 18% of route positions are suitable landing centers (about
81% in v0.5.1). The narrowest passages preserve six usable rows across the
scout's width. The expedition includes variations of flying/swimming enemies,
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
- Two visible landing legs, automatic deployment/retraction, and shorter legal ledges.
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
terrain reachability, and assisted missions.
Native terminal input and rendering are tested using a Linux pseudo-terminal.
Windows itself has not been tested in this environment.
