# Changelog

## 1.1.0

Downloads: [Forge 1.20.1](releases/1.1.0/warfare_vehicles-1.1.0-forge-mc1.20.1.jar) ·
[NeoForge 1.21.1](releases/1.1.0/warfare_vehicles-1.1.0-neoforge-mc1.21.1.jar)

Requires SuperB Warfare 0.8.9.2 or newer for the same Minecraft version.

### New
- **Yamato-class battleship** (IJN Yamato, 1945), built at 1:1.5 like the Zumwalt: 175 blocks long.
  - Crafted on the vehicle assembling table (water category), or taken from the creative tab as a crate.
  - Its hull and superstructure are solid like blocks: walk the decks and park vehicles on it, and ramming damages both sides.
  - Slow, heavy handling. The funnel smokes while it is under way.
  - Four crew seats, whose camera orbits a point high above the middle of the ship (forward it looks over most of the ship, abeam it shows the whole ship broadside), with a fixed centre crosshair. Each gun mount lays itself onto the point under the crosshair on its own.
    - Helm: steers and fires the four 46 cm triple turrets as a 12-gun salvo. AP shells, or Type 3 anti-aircraft shells that burst near aircraft. A fourth turret sits aft where the aircraft catapults were.
    - Secondary gunner: the two 15.5 cm triple turrets (AP or HE).
    - Heavy AA gunner: six 12.7 cm twin mounts with proximity-fused shells.
    - Light AA gunner: ten 25 mm triple mounts.
  - AA gunners lock on the same way as SBW's CIWS: hold the vehicle seek key on a target until it locks. The guns then track the locked target and aim ahead of it. The fire control is old, so the guns wander and the shells spread.
  - Guns fire in turn from mounts laid on the target, or as near it as their stops and depression allow. The AA mounts train all round, and no gun fires into the ship itself.
  - The AA gunners sight and fire like SBW's HPJ-11 CIWS: SBW's CIWS crosshair (it shows where the guns are actually pointing) and zoom sight, and a HUD with a compass, bearing, elevation and range. The guns lock on within 512 m and 20°. They use SBW medium (12.7 cm) and small (25 mm) AA shells.
  - Barrels recoil and throw out muzzle smoke. Propellers and rudders move with the helm.
  - Built for performance: 72 bones and under 6,000 polygons, with every non-moving part drawn as one piece.
- **Anti-aircraft shell**: a proximity-fused shell that explodes next to aircraft, missiles, phantoms and players flying with elytra.

### Changes
- The Zumwalt and the Yamato now share one warship base: ship handling, the solid hull, carrying riders and ram damage. The Zumwalt behaves as before.
- Right-clicking anywhere on either ship's hull boards it.
- The Yamato crate now shows a picture of the ship, like the Zumwalt's.
- Yamato: rebuilt tower bridge (tapering tower with a rounded face, enclosed compass bridge and platform lips).
- Yamato: the kill feed shows the gun that fired (main, secondary or 25 mm AA).
- Yamato: no firing sound when no gun can bear or fire clear of the ship.
- Yamato: the 12.7 cm AA (seat 3) locks 30% slower; the 25 mm AA (seat 4) overheats after about 15 s of continuous fire.
- Yamato: camera pivot raised above the tower so the crosshair isn't on it.
- Radar scopes (RAH-66 and Zumwalt) redrawn: smooth rings and bearing ticks, a fading sweep, a heading mark, and contacts shown with SBW's vehicle category symbols (helicopter, plane, ship...).
- Zumwalt: Stealth Mode for the driver (seat 1) on the flare key: 60 s during which seekers and radars can't find the ship and homing missiles lose it, then 400 s to recharge.
- Zumwalt: the bow sonar dome is now a faired, rounded forefoot.
- Zumwalt: vehicles that stop on the helipad are anchored to it; destroyed ones are released and fall.
- Zumwalt: right-clicking a vehicle anchored on the helipad boards that vehicle instead of the ship.
- Zumwalt: the RAH-66 lowers its gear anywhere within 7 blocks sideways and 8 blocks above the helipad and keeps it down there; an anchored helicopter is let go only once its rotors make enough lift to rise off the pad.
- Zumwalt: Tomahawks pull up gradually instead of snapping upward near their ship.
- RAH-66: the main gear well no longer pokes through the closed gear doors.
- RAH-66: the stub wings now join the fuselage (there was a gap at the root).
- RAH-66: Hydra rockets leave the pod slowly and accelerate to full speed, so they are seen coming out of the pod.
- Recipes: the Zumwalt now takes 5 large battery packs (instead of 20 medium); the Yamato takes 10 large battery packs (instead of 32 medium) and 8 heavy armament modules (instead of 12).
- Zumwalt deckhouse rebuilt to match the real ship.
  - The tower is a frustum standing on the deck. Every face (front, back, both sides and a wide chamfer facet at each front corner, reaching out to the hull side at the deck) is one flat plate leaning in all the way from the deck to the roof. The aft corners are square, as on the real ship.
  - The roof is flat, with its front corners cut by the chamfers, and carries the mast, antennas and low equipment boxes toward the front.
  - Behind the tower sits a separate, lower hangar block with its own leaning sides, chamfered aft corners and sloped aft face. The Mk 46 mounts sit on its flat roof.
  - The forward SPY-3 array is a flat panel set flush into the front face.
- Zumwalt retextured everywhere except the main deck, which is unchanged.
  - Light haze grey painted steel, with fine grain, a slight tone change from plate to plate and very faint plate seams.
  - Upward faces and the upper edges of each facet are lighter, and the waterline and corners darker, so the facets read clearly. No doors, rust or dirt.
  - A row of straight, framed bridge windows runs across the front of the tower.
  - Red anti-fouling and a black boot-top below the waterline, the "1000" hull number on both bow sides, and bronze propellers.
- Zumwalt helipad repainted like the real flight deck.
  - Dark non-skid with a grid of tie-down points, lighter deck-edge strips with red edge lights, and a white border.
  - A solid centreline, the landing circle with its centre spot toward the hangar end, and two dashed athwartships lines.
  - Helicopters now dock on the new circle, 7 m further forward than before.

## 1.0.1

Downloads: [Forge 1.20.1](releases/1.0.1/warfare_vehicles-1.0.1-forge-mc1.20.1.jar) ·
[NeoForge 1.21.1](releases/1.0.1/warfare_vehicles-1.0.1-neoforge-mc1.21.1.jar)

Requires SuperB Warfare 0.8.9.2 or newer for the same Minecraft version.

### New
- **NeoForge 1.21.1 support**: released as its own jar next to the Forge 1.20.1 one, the same way SuperB Warfare ships.
- **Reverse crafting**: an RIM-174 SM-6 splits back into 2 RIM-162 ESSMs, and a CPS into 2 BGM-109 Tomahawks.

### Changes
- **Missile recipes**
  - RIM-162 ESSM uses copper plates instead of iron or steel ingots.
  - BGM-109 Tomahawk adds steel ingots.
  - Neither one matches SuperB Warfare's own missile recipes any more.
  - RIM-174 SM-6 is crafted from 2 ESSMs (no missile engine).
  - CPS is crafted from 2 Tomahawks (no extra missile engines).
- **RAH-66 Comanche**: the AGM-114 Hellfire cooldown is now 1 second (was 5 seconds).
- **Files**: jar names now include the loader and Minecraft version.

### Fixes
- **Docking on the Zumwalt** (reworked)
  - Helicopters can dock again: the "DOCK WITH ZUMWALT" prompt shows, and a helicopter landing on the deck stays on it.
  - Docking goes in a fixed order: the helicopter lines up over the centre of the pad holding its height, lowers its landing gear, hovers a moment, then descends and is anchored when the gear touches the pad. Only then do the rotors spin down.
  - Smooth all the way: no jumps, bounces or snaps, no sinking through the deck into the sea, and the parked helicopter stays glued to the pad.
  - The pilot is no longer thrown out of the seat and the helicopter no longer teleports away, also on a Zumwalt floating on water.
  - Getting out while docking no longer makes the helicopter fall or teleport: it finishes the landing on its own.
  - Docking no longer turns itself off while the key is held, and no longer releases a smoke screen or flares.
  - The RAH-66 keeps its landing gear down while parked on the pad.
  - Helicopters can't dock while the Zumwalt is moving (no prompt), and a docking in progress is cancelled if the ship starts moving.
- **Zumwalt hull is solid like blocks**
  - Players and mobs can walk on the decks and roofs, and every vehicle collides with it, lands on it and rests on it like on blocks. Helicopters can simply land on the helipad and stay there; docking (V) is optional and still anchors and charges them.
  - Anything resting on the ship is carried along as it sails and turns.
  - Ramming it, or landing on it too hard, damages the vehicle and the Zumwalt alike.
- **Zumwalt model**
  - Closed the holes in the hangar roof at the tower's aft corners.
  - Removed the jagged, crack-like panel lines on the tower's slanted corner faces.

## 1.0.0
- First release: Zumwalt-class destroyer, RAH-66 Comanche and jet ski for SuperB Warfare (Forge 1.20.1).
