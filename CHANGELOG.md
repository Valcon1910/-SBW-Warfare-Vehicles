# Changelog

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
- **Docking on the Zumwalt**
  - Helicopters can dock again: the hull is solid on the pilot's screen too, so a helicopter landing on the deck stays on the pad and the "DOCK WITH ZUMWALT" prompt shows.
  - No more sinking through the deck into the water while the helicopter is lowered onto the pad.
  - Smooth docking: the pilot's own game flies the helicopter along an eased path (across, then down onto the pad, keeping its momentum), and the server anchors it when it arrives, so there are no jumps, bounces or snaps.
  - Docking no longer throws the pilot out of the seat or teleports the helicopter away: the server never pushes or pins a helicopter a player is flying, and works on ships floating on water as well.
  - Docking goes in a fixed order: the helicopter lines up over the centre of the pad holding its height, lowers its landing gear, hovers a moment, then descends and is anchored when the gear touches the pad.
  - Getting out of a helicopter while it docks no longer makes it fall or teleport: it finishes the landing smoothly on its own.
  - Empty helicopters parked on the deck no longer drop through it on other players' screens.
  - Helicopters can't dock while the Zumwalt is moving (no prompt), and a docking in progress is cancelled if the ship starts moving.
- **Zumwalt hull is solid like a wall**: vehicles that fly or sail into it stop dead against it instead of bouncing off. A hard hit still damages the vehicle, but ramming never damages the Zumwalt.
  - The helicopter is anchored first and only then spins its rotors down, and it stays glued to the pad on the pilot's screen the whole time (it no longer falls into the water and snaps back).
  - Docking no longer turns itself off while the key is held, so the helicopter lands and is anchored every time.
  - Docking no longer releases a smoke screen or flares.
  - The RAH-66 lowers its landing gear once it is lined up over the pad and keeps it down while parked.
- **Zumwalt model**
  - Closed the holes in the hangar roof at the tower's aft corners.
  - Removed the jagged, crack-like panel lines on the tower's slanted corner faces.

## 1.0.0
- First release: Zumwalt-class destroyer, RAH-66 Comanche and jet ski for SuperB Warfare (Forge 1.20.1).
