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
