# Changelog

## 1.1.8

Downloads: [Forge 1.20.1](releases/1.1.8/warfare_vehicles-1.1.8-forge-mc1.20.1.jar) ·
[NeoForge 1.21.1](releases/1.1.8/warfare_vehicles-1.1.8-neoforge-mc1.21.1.jar)

### Yamato
- The 12.7 cm mounts are round gunhouses on round platforms, slightly wider than the platform. Turning them no longer opens gaps.
- Gun barrels have a gun-metal finish, shaded round the barrel, with reinforcing bands.

## 1.1.7

Downloads: [Forge 1.20.1](releases/1.1.7/warfare_vehicles-1.1.7-forge-mc1.20.1.jar) ·
[NeoForge 1.21.1](releases/1.1.7/warfare_vehicles-1.1.7-neoforge-mc1.21.1.jar)

### Yamato
- The funnel cap is black all over.
- The inner row of 12.7 cm mounts is removed (their tubs overlapped the outer row). 6 twin mounts remain.
- AA mount bases, tubs and barrels are painted like the rest of the ship.
- The radar panel and topmast on top of the tower are removed.
- Main turrets: the skirt follows the gunhouse outline, and the barbette stays hidden underneath it.

## 1.1.6

Downloads: [Forge 1.20.1](releases/1.1.6/warfare_vehicles-1.1.6-forge-mc1.20.1.jar) ·
[NeoForge 1.21.1](releases/1.1.6/warfare_vehicles-1.1.6-neoforge-mc1.21.1.jar)

### Yamato
- The secondary turrets' barbettes cover the whole gunhouse, so the gap under the overhang is gone.
- The raised No.2 main turret's skirt reaches down to the deck, and No.4 sits on the deck.

## 1.1.5

Downloads: [Forge 1.20.1](releases/1.1.5/warfare_vehicles-1.1.5-forge-mc1.20.1.jar) ·
[NeoForge 1.21.1](releases/1.1.5/warfare_vehicles-1.1.5-neoforge-mc1.21.1.jar)

### Yamato
- The texture is fully opaque, fixing see-through specks on turret and mount edges.
- The hull plate lines are straight bands of even width.
- The stern anchor is removed.

## 1.1.4

Downloads: [Forge 1.20.1](releases/1.1.4/warfare_vehicles-1.1.4-forge-mc1.20.1.jar) ·
[NeoForge 1.21.1](releases/1.1.4/warfare_vehicles-1.1.4-neoforge-mc1.21.1.jar)

### Yamato
- Main turrets are closed underneath: no more holes.
- The tripod on the secondary turrets is removed.
- The 12.7 cm and 25 mm mounts are painted like the turrets.
- The director sits directly on the tower again, with no gap.
- The bridge platform is gone, so the lower window band runs on a single wall.
- New funnel: a smooth raked trunk cut off by a flat black cap, with nothing poking out of the top.
- Removed the floating deck boxes (bollards) and the small 25 mm mount beside the forward main turrets. 10 × 25 mm mounts remain.
- 84 bones, about 6,300 polygons.

## 1.1.3

Downloads: [Forge 1.20.1](releases/1.1.3/warfare_vehicles-1.1.3-forge-mc1.20.1.jar) ·
[NeoForge 1.21.1](releases/1.1.3/warfare_vehicles-1.1.3-neoforge-mc1.21.1.jar)

- Yamato: the mainmast and its ladder antenna are removed, and so are the rangefinder arms sticking out of the sides of the tower top.
- Yamato: the 15.5 cm turrets stand on wide armoured barbettes (no thin column). The loose AA-shelter boxes and the rangefinder hoods on the turret sides are gone, and the rangefinders stay inside the gunhouse walls.
- Yamato: the 12.7 cm mounts sit far enough outboard that their round tubs no longer clip into the deckhouse.

## 1.1.2

Downloads: [Forge 1.20.1](releases/1.1.2/warfare_vehicles-1.1.2-forge-mc1.20.1.jar) ·
[NeoForge 1.21.1](releases/1.1.2/warfare_vehicles-1.1.2-neoforge-mc1.21.1.jar)

### Yamato changes
- Every gunner seat now uses the ship's third-person camera.
- The 25 mm mounts that hung over the deck edge are moved inboard.
- The 12.7 cm gunhouses sit down in their tubs, with no gap at the base.
- AA mounts can't train round to face the ship: about 85° either side of abeam.
- Funnel: centred on its base, searchlight platforms removed, cap plain black.
- Tower: simpler (no extra platforms or radar horns), with cleaner window bands and tier lines.
- Painted doors and rust streaks removed.
- About 6,800 polygons.
- The recipe no longer needs a radar module.
- Silenced the deprecation warning when building VlsMissileEntity.

## 1.1.1

Downloads: [Forge 1.20.1](releases/1.1.1/warfare_vehicles-1.1.1-forge-mc1.20.1.jar) ·
[NeoForge 1.21.1](releases/1.1.1/warfare_vehicles-1.1.1-neoforge-mc1.21.1.jar)

### Yamato changes
- **Performance**: the model is down from 304 to 88 bones and from 13,645 to about 7,300 polygons. Every part that never moves is now drawn as a single piece.
- **Fewer guns**: 12 × 25 mm triple mounts (was 50). The 25 mm singles, the turret-roof mounts and the 13.2 mm machine guns are gone.
- **Stern**: the catapults, aircraft crane and floatplanes are replaced by a fourth 46 cm triple turret facing aft. The helm fires a 12-gun salvo.
- **Aiming**: gunners' views are free. The camera no longer turns with the ship, there is no mouse slow-down or camera shake, and the crosshair stays fixed at the centre. Each turret lays itself onto the crosshair point on its own.
- **Anti-aircraft lock-on**: put the crosshair on an aircraft, missile, phantom or elytra flyer to lock it. The AA guns then track it and aim ahead of it until the lock breaks. Fire control is deliberately old: the mounts wander off the aim and the shells spread.
- **Funnel smoke** while the ship is under way, thicker at speed.
- **Textures**: riveted steel plating on the forecastle and quarterdeck; plating, rivets, doors, rust streaks and funnel soot above deck; sharper texture overall.

## 1.1.0

Downloads: [Forge 1.20.1](releases/1.1.0/warfare_vehicles-1.1.0-forge-mc1.20.1.jar) ·
[NeoForge 1.21.1](releases/1.1.0/warfare_vehicles-1.1.0-neoforge-mc1.21.1.jar)

Requires SuperB Warfare 0.8.9.2 or newer for the same Minecraft version.

### New
- **Yamato-class battleship** (IJN Yamato as of April 1945), built at 1:1.5 like the Zumwalt: 175 blocks long.
  - Crafted on the vehicle assembling table (water category), or taken from the creative tab as a crate.
  - Its hull and superstructure are solid like blocks, as on the Zumwalt: walk the decks, park vehicles on it, and ramming damages both sides.
  - Slow, heavy handling: about 0.7 blocks per tick flat out, a long acceleration and a wide turning circle.
  - Four crew seats. Each gunner's guns lay onto whatever is under the crosshair: every mount trains toward it from where it stands and elevates for its own shell's trajectory.
    - Helm: steers and fires the three 46 cm triple turrets. Armour-piercing shells, or Type 3 anti-aircraft shells that burst near aircraft.
    - Secondary gunner: the two 15.5 cm triple turrets (AP or HE).
    - Heavy AA gunner: the twelve 12.7 cm twin mounts, firing proximity-fused shells.
    - Light AA gunner: the fifty 25 mm triple mounts and the two 13.2 mm machine guns.
  - Guns fire in turn and only from mounts that bear on the target, never into the ship itself. If none bears, nothing is fired and no ammunition is used.
  - Barrels recoil and throw out muzzle smoke when they fire. Propellers and rudders move with the helm.
  - Main battery: about 10 seconds to reload a nine-gun salvo, and roughly 400–600 blocks of range.
- **Anti-aircraft shell**: a proximity-fused shell that explodes next to aircraft, missiles, phantoms and players flying with elytra.

### Changes
- The Zumwalt and the Yamato now share one warship base: ship handling, the solid hull, carrying riders and ram damage. The Zumwalt behaves as before.
- Right-clicking anywhere on either ship's hull boards it.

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
