# Changelog

## 1.0.1

Downloads: [Forge 1.20.1](releases/1.0.1/warfare_vehicles-1.0.1-forge-mc1.20.1.jar) ·
[NeoForge 1.21.1](releases/1.0.1/warfare_vehicles-1.0.1-neoforge-mc1.21.1.jar)

Requires SuperB Warfare 0.8.9.2 or newer for the same Minecraft version.

### New
- NeoForge 1.21.1 version, released as its own jar next to the Forge 1.20.1 one (the same way SuperB Warfare ships).
- Reverse crafting: an RIM-174 SM-6 splits into 2 RIM-162 ESSMs, and a CPS splits into 2 BGM-109 Tomahawks.

### Changes
- RIM-162 ESSM uses copper plates (no iron or steel ingots) and BGM-109 Tomahawk adds steel ingots, so neither matches SuperB Warfare's medium anti-air or large anti-ground missile recipe.
- RIM-174 SM-6 is crafted from 2 ESSMs (no missile engine needed).
- CPS is crafted from 2 Tomahawks (no extra missile engines).
- RAH-66 Comanche: the AGM-114 Hellfire now has a 1-second cooldown between shots (was 5 seconds).
- Jar names now include the loader and Minecraft version.

### Fixes
- Docking: the helicopter is anchored to the pad first and only then spins its rotors down, so it no longer drops into the water before snapping onto the pad.
- RAH-66: the landing gear comes down once it is lined up over the Zumwalt's pad and stays down while parked.
- Docking: the hull stays solid for the docking helicopter on the pilot's screen, so it no longer sinks through the deck while it is lowered onto the pad.
- Zumwalt: closed the holes in the hangar roof at the tower's aft corners.
- Zumwalt: no more jagged, crack-like panel lines on the tower's slanted corner faces.
- Helicopters can dock again: the Zumwalt's hull is now solid on the pilot's own screen too, so a helicopter landing on the deck stays on the pad instead of sinking through it below the docking zone (the "DOCK WITH ZUMWALT" prompt now shows).
- Docking a helicopter on the Zumwalt no longer releases a smoke screen or flares.
- Docking no longer switches itself off while the key is held, so the helicopter now lands on the pad and is anchored to the ship.

## 1.0.0
- First release: Zumwalt-class destroyer, RAH-66 Comanche and jet ski for SuperB Warfare (Forge 1.20.1).
