# Warfare Vehicles 1.1.0

Changes since 1.0.1.

Downloads: [Forge 1.20.1](warfare_vehicles-1.1.0-forge-mc1.20.1.jar) ·
[NeoForge 1.21.1](warfare_vehicles-1.1.0-neoforge-mc1.21.1.jar)

Requires SuperB Warfare 0.8.9.2 or newer for the same Minecraft version.

### New
- Added the Yamato-class battleship, a 175-block heavy warship for four crew.
  - Crafted on the vehicle assembling table (water category) from 128 steel blocks, 4 large propellers, 8 heavy armament modules and 10 large battery packs, or taken from the creative tab as a crate.
  - Solid hull: walk the decks, park vehicles on board, and ram other vehicles (both sides take damage).
  - Slow and heavy to steer; the funnel smokes while it moves.
  - Every seat shares one camera that orbits high above the ship, with a fixed centre crosshair; the guns of each seat lay onto whatever the crosshair points at.
    - Seat 1 (helm): steers and fires the main battery as a full salvo, with armour-piercing shells or anti-aircraft shells that burst next to aircraft.
    - Seat 2: the secondary turrets, with armour-piercing or high-explosive shells.
    - Seat 3: heavy anti-aircraft guns with proximity-fused shells.
    - Seat 4: light anti-aircraft guns with a fast rate of fire; they overheat after about 15 s of continuous fire.
  - The anti-aircraft seats lock on like SBW's CIWS: hold the seek key on a target until it locks, and the guns lead it. They use SBW's CIWS crosshair, zoom sight and a HUD with bearing, elevation and range.
  - Guns only fire from mounts that can bear on the target and won't hit the ship; if none can, nothing fires. Barrels recoil and smoke, and the kill feed shows which gun scored the kill.

### Changes
- Zumwalt: Stealth Mode for the driver (seat 1) on the flare key: 60 s during which seekers and radars can't find the ship and homing missiles lose it, then 400 s to recharge.
- Zumwalt: right-clicking anywhere on the hull boards it; right-clicking a vehicle parked on the deck boards that vehicle instead.
- Zumwalt: vehicles that stop on the helipad are anchored to it; destroyed ones are released and fall.
- Zumwalt: the RAH-66 lowers its gear anywhere within 7 blocks sideways and 8 blocks above the helipad and keeps it down there; an anchored helicopter is let go only once its rotors make enough lift to rise off the pad.
- Zumwalt: Tomahawks pull up gradually instead of snapping upward near their ship.
- Zumwalt: recipe now takes 64 steel blocks (instead of 124) and 5 large battery packs (instead of 20 medium).
- Zumwalt deckhouse rebuilt to match the real ship.
  - The tower is a frustum standing on the deck. Every face (front, back, both sides and a wide chamfer facet at each front corner, reaching out to the hull side at the deck) is one flat plate leaning in all the way from the deck to the roof. The aft corners are square, as on the real ship.
  - The roof is flat, with its front corners cut by the chamfers, and carries the mast, antennas and low equipment boxes toward the front.
  - Behind the tower sits a separate, lower hangar block with its own leaning sides, chamfered aft corners and sloped aft face. The Mk 46 mounts sit on its flat roof.
  - The forward SPY-3 array is a flat panel set flush into the front face.
  - The bow sonar dome is now a faired, rounded forefoot.
- Zumwalt retextured everywhere except the main deck, which is unchanged.
  - Light haze grey painted steel, with fine grain, a slight tone change from plate to plate and very faint plate seams.
  - Upward faces and the upper edges of each facet are lighter, and the waterline and corners darker, so the facets read clearly. No doors, rust or dirt.
  - A row of straight, framed bridge windows runs across the front of the tower.
  - Red anti-fouling and a black boot-top below the waterline, the "1000" hull number on both bow sides, and bronze propellers.
- Zumwalt helipad repainted like the real flight deck.
  - Dark non-skid with a grid of tie-down points, lighter deck-edge strips with red edge lights, and a white border.
  - A solid centreline, the landing circle with its centre spot toward the hangar end, and two dashed athwartships lines.
  - Helicopters now dock on the new circle, 7 m further forward than before.
- Radar scopes (RAH-66 and Zumwalt) redrawn: smooth rings and bearing ticks, a fading sweep, a heading mark, and contacts shown with SBW's vehicle category symbols (helicopter, plane, ship...). The Zumwalt's sweeps twice as fast as the RAH-66's.
- RAH-66: the main gear well no longer pokes through the closed gear doors.
- RAH-66: the stub wings now join the fuselage (there was a gap at the root).
- RAH-66: Hydra rockets leave the pod slowly and accelerate to full speed, so they are seen coming out of the pod.
