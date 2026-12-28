# Design reference: Y-Wing II on the Heathkit H89

The supplied original disk image was reviewed again by extracting its program
and inspecting the static machine-code paths for contour generation, descent,
and landing. These are design observations, not a port or a reconstruction
of the original program or level.

- Contour generation works incrementally across screen columns, maintaining
  upper and lower profiles and selecting slope directions as the route advances.
  The resulting angular terrain is not primarily long landing platforms.
- The code contains separate terrain, descent/landing, and servicing routines.
  The landing path tests adjacent level terrain before entering servicing.
- Landing is visually and mechanically distinct from normal flight; recovery
  requires reaching appropriate ground rather than merely waiting in mid-air.

The v0.6.0 implementation expresses those ideas independently: a new seeded
run-length terrain generator, short recovery ledges, fixed and randomized
constrictions, whole-scout clearance checks, and two visible character-cell
landing legs. All levels, program logic and artwork in this release are original.
No original disk, binary, terrain data, or extracted glyph tables are included.
The original was statically analyzed, not exhaustively emulated in this pass.

## v0.7.0 review

The new supplied H17 raw disk and H17D container were identified as the first
and second original games from their embedded title strings. The supplied
emulator screenshot confirms the monochrome character-cell contour presentation.
The historical disk programs were not emulated or decompiled for this release.
The new route tree, spider behavior, and touchdown-only gear are independent
implementations in Phosphor Frontier; no original game bytes, assets, or
level geometry are included.

## v0.9.1 phone-video review

The supplied 170-second recording was visually sampled at several points.
At approximately 15 and 30 seconds, trains of projectiles are visible in
rising and falling forward directions. Around 73 and 85 seconds, suspended
enemies are shown dropping into the flight corridor. Around 122 seconds a
visibly inverted/disrupted enemy body is present below and ahead of the ship.
The user's gameplay description supplies the second-hit wreck-clearing rule
and the ground-impact rule; the recording is useful qualitative reference,
not a frame-exact specification. The new PF effects are independent original
three-cell debris and short punctuation bursts, with no reference-game data.

Default WASD uses cardinal directions, with a screen-column-stable vertical
trajectory. An optional forward-angle setting allows a comparison with the
rising/falling style in the footage. Neither setting controls ship motion.

## v0.9.2 trajectory correction

Additional denser visual review around 30.5 seconds and 112.9–113.3
seconds shows projectiles traveling forward in rising and falling streams.
The user's clarification identifies a progressive bend as the desired
mechanic, rather than straight vertical fire or a fixed diagonal. PF
implements its own integer-cell curved path with an initially horizontal
launch and an increasing turn, and a short original character-cell trace.
Enemy and impact animations from the prior release are unchanged.
