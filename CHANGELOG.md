# Changelog

## 1.1.0

Downloads: [Forge 1.20.1](releases/1.1.0/warfare_vehicles-1.1.0-forge-mc1.20.1.jar) ·
[NeoForge 1.21.1](releases/1.1.0/warfare_vehicles-1.1.0-neoforge-mc1.21.1.jar)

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
  - Lighter on performance: lighter funnel and gun smoke, no smoke spawned far from the camera, and the guns-bear check runs once per tick.
- Added the Gerald R. Ford-class aircraft carrier, a 221-block supercarrier for eight crew, with a working flight deck.
  - Crafted on the vehicle assembling table (water category) from 192 steel blocks, 4 large propellers, a radar module, 6 heavy armament modules, 16 large battery packs and 8 large motors, or taken from the creative tab as a crate.
  - Aircraft park on the flight deck: up to six, each with its own spot. When the deck is full, the rest stay in the ship's storage as crates, and an aircraft that lands on a full deck is packed into one.
  - Any SBW or Warfare Vehicles airplane or helicopter that fits can be carried. The B-52 and the AC-130 are too big.
  - Seat 3 (air boss) opens the Flight Deck screen: bring a crate up from the hangar by elevator, board a parked aircraft, or store it again. You can also right-click a parked aircraft to board it.
  - Taking off: press W in a parked airplane and it taxis to a free catapult by itself. The blast deflector rises behind it; press jump to launch. The pull is even all the way down the track, and the ship's own speed is added on top. Helicopters lift off from where they stand.
  - Landing: come in low over the stern along the angled deck and one of three wires catches you. Leave the cockpit and the aircraft is towed to a free spot.
  - Each launch uses energy from the ship; the reactors make it up again. Parked aircraft are charged from the ship.
  - Seat 1 (helm): steers, and has no weapons. The Stern / Hangar Door key (G) opens the hangar doors and the Side Ramp / Elevators key (B) lowers the elevators.
  - Seat 2 (weapons officer): 16 RIM-162 ESSM and 42 RIM-116 missiles from launchers on both sides. Both need a locked target in the air.
  - Seats 4 to 6: one 20 mm Phalanx each, with lock-on. While its seat is empty, a Phalanx fires by itself at incoming missiles and at whoever attacks the ship.
  - Seats 7 and 8: the 25 mm Mk 38 guns and .50 calibre machine guns of the port and starboard side.
  - Solid all the way through: walk the flight deck and the 131-block hangar, and ride the elevators.
- Added the USS Independence (LCS-2) littoral combat ship, an 86-block trimaran for seven crew, and the fastest ship of the fleet.
  - Crafted on the vehicle assembling table (water category) from 40 steel blocks, 4 large propellers, a radar module, 3 heavy armament modules, 4 large battery packs and 2 large motors, or taken from the creative tab as a crate.
  - Seat 1 (helm): steers and fires both main weapons: the 57 mm Mk 110 gun on the bow and the SeaRAM launcher on the hangar roof, which holds 11 RIM-116 missiles. For the SeaRAM, hold the seek key on an aircraft or missile until it locks, then fire. It also turns to incoming missiles by itself and shoots them down.
  - Seats 2 to 5: four .50 calibre machine guns, two on each side.
  - The flare key launches decoys from both sides of the ship.
  - Flight deck: helicopters land, dock and ride along as on the Zumwalt. Seat 6 launches them from crates in the ship's storage, and seat 7 puts you in the aircraft on the pad. The Stern / Hangar Door key opens the hangar.
  - Mission bay: the Side Ramp key (B) lowers a ramp to the water, so swimmers can climb aboard. It only comes down when the ship is almost stopped, and folds up by itself when she gets under way.
  - Waterjets instead of propellers: they churn up a long white wake.
  - New ammunition: the RIM-116 RAM.
- The Independence comes in two crates, one for each module. Both are crafted on the vehicle assembling table from the same materials, and the pictures on the crates tell them apart.
  - Normal module: the ship described above.
  - Strike module: land attack only. The SeaRAM, the 57 mm gun and the machine guns are gone, so decoys are its only defence against missiles. Five crew.
  - Seat 1 (helm): eight Naval Strike Missiles that skim the waves or follow the ground, and 24 Hellfires that launch straight up from a module on the bow, whose lids open when you select them. Both fly to a locked target or to the point under the crosshair, and only strike targets on land or at sea.
  - Seats 2 and 3: a 30 mm Mk 46 gun each on the hangar roof, with armour-piercing or high-explosive shells.
  - Seats 4 and 5: the helicopter launch menu and the aircraft on the pad. The flight deck, hangar, mission bay and ramp are the same on both ships.
  - New ammunition: the RGM-184 Naval Strike Missile, crafted from a seeker, high-energy explosives, a missile engine, copper plates and steel ingots. The Hellfires use SuperB Warfare's medium anti-ground missile, like the Comanche's.
- Added the B-52H Stratofortress, an eight-engined heavy bomber with a 57-block wingspan, for a crew of three.
  - Crafted on the vehicle assembling table (aircraft category) from 24 steel blocks, 8 large motors, 2 heavy and 3 medium armament modules, a radar module, 3 large battery packs and 10 wheels, or taken from the creative tab as a crate.
  - Heavy to turn and slow to climb. It needs a long, straight runway: about 150 blocks before the wheels leave the ground. The landing gear, bomb bay doors, flaps and spoilers all move, the wings bend upwards in flight, and the engines trail smoke.
  - Seat 1 (pilot): flies, drops bombs and launches cruise missiles.
    - 27 Mk 82 or 9 Mk 84 bombs from the bomb bay. Tap fire for one bomb or hold it for a carpet; the doors open by themselves first, and shut again about three seconds after the last bomb.
    - 12 AGM-86B cruise missiles under the wings. They drop clear, unfold their wings and fly low to the target: one you have locked, a marked one on the ground or at sea, or the point under the crosshair. Marked targets each get one before any gets a second, vehicles first.
    - Press the new Target Marking key (Z) to switch marking on or off. It works like the lock-on, but without aiming or holding the key: while it is on, every target in range (512 blocks) and in sight is locked and marked, however many there are and wherever you look. Friendly, cloaked and smoke-covered targets are left out, and so are animals, villagers and golems unless they attack you.
  - The 20 mm tail gun works by itself while nobody sits in its seat. It fires at whatever is marked and at anything that attacks the bomber: whoever hits it, shoots past it or has a missile on its way. It covers the rear of the aircraft, aims ahead of moving targets and holds fire when the tail is in the way. It only works with someone on board.
  - Seat 2 (tail gunner): whoever sits here takes the gun over, and it stops firing at marks and attackers by itself until they leave. Hold the seek key on a target until it locks, and the gun follows it and aims ahead of it. It loads anti-aircraft or high-explosive rounds.
  - Seat 3: a passenger seat beside the pilot.
  - The whole crew sees a red X with the distance on every marked target, wherever they look and however the bomber turns; when a target is off the screen, an arrow at the edge points to it. Attackers get amber boxes. The pilot also sees what the tail gun is doing, or that it is manned.
  - New ammunition: the AGM-86B cruise missile, crafted from a seeker, high-energy explosives, a missile engine, copper plates and steel ingots. Bombs and the tail gun use SuperB Warfare's own ammunition.
- Added the Virginia-class attack submarine, a 77-block boat for four crew.
  - Crafted on the vehicle assembling table (water category) from 96 steel blocks, a large propeller, a radar module, 6 heavy armament modules, 8 large battery packs and 2 large motors, or taken from the creative tab as a crate.
  - Dives and surfaces: the helm holds Shift to dive and Space to come up. The ordered depth moves while the key is held and the boat follows it, tilting bow-down as it dives and bow-up as it rises, then holds that depth. It settles on the sea bottom instead of diving into it, and holds its depth if everyone leaves.
  - Depth gauge on the right of the screen: a moving depth scale with the surface and the sea bottom drawn on it, the boat's depth and the ordered depth, the rate of climb or dive, the water under the keel, and whether the boat is surfaced, at periscope depth, diving, surfacing, submerged or on the bottom.
  - The crew never run out of air and see clearly under water (Conduit Power) while submerged. Every seat's camera orbits above the boat and follows it under the surface when it is submerged.
  - The masts are raised at periscope depth and above, and slide down into the sail when the boat goes deeper.
  - Seat 1 (helm): steers, dives and fires 4 Mk 48 torpedoes from the bow tubes. Locked on a ship or boat (hold the seek key), a torpedo homes on it, runs below the surface and goes off under its hull; unlocked, or locked on anything that isn't afloat, it runs to the point under the crosshair.
  - Also from seat 1: 12 Tomahawks from the vertical launch tubes, fired even while submerged: the hatch opens, the missile rises through the water in a trail of bubbles and its motor lights as it breaks the surface.
  - New ammunition: the Mk 48 ADCAP torpedo, crafted from a seeker, high-energy explosives, TNT, a missile engine and steel ingots.
- Added the Boeing AH-64E Apache, an armoured two-seat attack helicopter.
  - Crafted on the vehicle assembling table (aircraft category) from 6 steel blocks, a large propeller, a propeller, 2 heavy armament modules, 3 wheels, 2 large motors and a radar module, or taken from the creative tab as a crate.
  - Seat 1 (pilot, the raised rear seat): flies and fires 38 Hydra 70 rockets and 8 AGM-114 Hellfires.
  - Seat 2 (gunner, in front): the 30 mm M230 chain gun under the nose, with a zoom sight and thermal view.
  - Longbow radar: press Z and the dome on the mast starts turning. It shows up to 16 targets on the ground or at sea within 384 blocks to both crew, and Hellfires fired without a lock go to the ones ahead, a different target for each missile.
- Added the Bell 360 Invictus, a fast and lightly armoured scout helicopter for two.
  - Crafted like the Apache, with 4 steel blocks and 1 heavy armament module.
  - Seat 1 (pilot): flies and fires 8 Hellfires from the internal bays. The bay doors open when you pull the trigger, the missile leaves, and they shut again by themselves.
  - Seat 2 (gunner): the 20 mm XM915 rotary cannon, with a zoom sight and thermal view.
  - Clean shape: with the bays shut and the landing gear up, missile locks and radars only pick it up at 60% of the usual distance. The screen shows whether it is stowed.
  - Boost: press Z and the extra power unit adds about 20% speed for 15 s, then recharges for 45 s.
  - The landing gear folds away by itself after take-off and comes down for landing, also over a ship's deck.
- Both helicopters carry flares and a radar scope, rest on their wheels, open their canopy doors when parked, and dock on the Zumwalt and the Independence.

### Automatic cloak (RAH-66 and Zumwalt)
- Replaces Stealth Mode. While it has a crew, the vehicle cloaks by itself: 29 s after it was last hit and, for the RAH-66, once it hasn't fired for 10 s. It fades out block by block and becomes invisible, crew included.
- Up close, a faint shimmer that bends and blurs whatever is behind it gives it away. Further off there is nothing to see.
- Cloaked, it doesn't show on radar, can't be locked on, and missiles chasing it lose it. SBW's name and health bar under the crosshair are hidden too.
- A hit drops the cloak at once. So does firing on the RAH-66, whose cannon first swings out of its fairing, so it starts firing about a second after the trigger is pulled.
- The Zumwalt can fire everything, automatic missile defence included, without losing its cloak. Its wake still shows while it moves.
- Below 40% health the cloak fails: the vehicle flickers into view and flashes up on enemy radars for a moment, more and more often the worse the damage.
- Even uncloaked, its shape fools seekers: they lock on from only half the usual distance and keep losing it, and about half of the missiles homing on it fly off to one side.
- The flare key now switches the cloak off and back on. The line under the crosshair shows CLOAKED, the seconds until it cloaks, CLOAK FAILING or CLOAK OFF.

### Fixes for all ships
- Standing on a moving ship no longer makes you slide toward the bow.
- A smaller vehicle touching a warship can no longer shove the whole ship aside.
- Players standing on a ship's deck are no longer kicked by servers for "flying".
- Looking up from the helm of the Zumwalt or the Independence no longer sinks the camera into the sea.
- The door key at the helm no longer opens the Curios inventory as well.

### Zumwalt anti-submarine missiles
- New weapon for the helm: the RUM-139 VL-ASROC. It launches from its cell on a booster, arcs over to the target and drops a Mk 54 torpedo on a parachute. The torpedo sheds the parachute in the water, circles down in search of the submarine and homes in on it.
- Hold the seek key to lock on to a ship, a boat or a submarine the sonar can hear. Unlocked, it goes to the point under the crosshair and the torpedo searches from there.
- The Zumwalt now hears submarines under water and shows them as a teal glow on its radar. A still one is heard within about 70 blocks, a fast one much further off, and the ship hears less the faster it moves.
- VL-ASROC and Tomahawks share the ten heavy launch cells. Each VL-ASROC on board takes one, up to five; Tomahawks fill the rest, or all ten if there are none. Tomahawks that no longer fit go back into the ship's storage.
- New ammunition: the RUM-139 VL-ASROC, crafted from a seeker, high-energy explosives, missile engines and steel ingots.
- The Zumwalt now throws up a bow wave and leaves a foaming wake.

### RAH-66 cockpit
- New window layout after the real prototypes: a flat windscreen with a small quarter light on each side, slanting pillars, a braced pilot's window and a square one for the gunner. The frames are olive like the hull and no longer stick out past the windows.
- Working displays at both seats:
  - a radar with a turning sweep, contacts and their distance;
  - a flight page for the pilot (horizon, heading, speed, height and climb) and a stores page for the gunner (rounds left and where the gun points);
  - an engine page (power, energy, hull) and a cloak page.
- Warning lights that blink for an incoming missile, engine damage, low energy, hull damage and sinking too fast near the ground, plus lights for the gear and the cloak.
- Rows of blinking panel lamps, and a stick, collective and pedals that move as the pilot flies.
- The displays start up one after another when someone gets in, glow at night, and flicker when the helicopter is badly damaged.
- Both seats sit slightly further back so the displays are in view.

### Missiles, torpedoes and explosions
- Every missile, rocket and torpedo now flies nose first. The models were turned round and flew tail first.
- All missiles, rockets, shells and torpedoes have new models at true scale, with their real boosters, folding fins, wings and markings.
- They fly like the real ones:
  - Tomahawks climb out on a booster, spread their wings, cruise low over the sea or ground and dive onto the target.
  - Conventional Prompt Strike lofts high and comes down at very high speed.
  - ESSM and SM-6 lead their target, burn their motor out and coast, and burst beside aircraft and missiles.
  - Mk 48 torpedoes search at the end of their run, come around again after a miss, and sink when the fuel runs out. They hit much harder: a salvo of four is meant to sink a destroyer.
  - The RAH-66 fires its own Hellfires and Stingers.
- Torpedoes steer clear of the sea bottom instead of running into it.
- Fixed missiles and torpedoes going off too early above or beside a ship, sometimes dozens of blocks away.
- Explosions, fire, smoke, missile trails and gun blasts are SuperB Warfare's own, so everything matches the rest of the mod. Explosions deep under water throw up a column of spray instead.
- Missile and rocket trails are sized to the motor and no longer have gaps.
- Blast damage to ships is measured from the hull instead of from the middle of the ship.

### Damage smoke and kill feed
- SuperB Warfare's smoke and fire from a damaged vehicle come out of its body, at several places, instead of from one point in the middle. More of them open up as it gets worse.
- The kill feed shows the weapon that scored the kill, for every weapon of every vehicle in the mod. Ramming shows the vehicle itself.

### Virginia (realism)
- New model after the real Block I boat, with fewer polygons than before.
- Dives slowly when stopped and faster under way, as the planes start to bite. The bow planes slide in when they aren't needed.
- Below 60% health the damaged hull limits how deep it can go.
- Hidden from radar and seekers once deeper than its masts reach.
- Tomahawks can't be launched from deeper than 45 m on the gauge.
- New passive sonar scope (top left) and a torpedo sight.

### Virginia: view and displays
- The sea looks like the sea. In place of the flat blue, colours fade with distance and get darker the deeper the boat goes, sunlight comes down in shafts and ripples over the hull and the sea bottom, the surface shimmers overhead, and specks drift past. It is darker at night, but the boat and the bottom nearby stay visible.
- Water runs off the lens when the camera breaks the surface, and the blue tint over the crew's eyes is gone.
- Zoomed in, the crew look through the round frame of the photonics mast on the sail.
- The camera stops at the sea bottom and cliffs instead of going inside them.
- New displays in one style:
  - a compass tape with the bow, the boat's heading and speed, and everything the sonar hears;
  - a smaller depth display that shows a slice of the sea around the boat, with periscope depth, the launch limit for Tomahawks, the depth the hull stands and the sea bottom;
  - a waterfall under the sonar scope with the noise from every side over the last half minute, and a bar that shows how far off the boat itself is heard.
- An enemy torpedo sets off a warning with its bearing and distance, and the edges of the screen pulse red. They also flash when the boat is hit.
- With a shader pack on, the pack draws the water; the displays stay the same.

### Model detail
- Every vehicle and weapon has a much more detailed texture, worked from photos of the real ones. No shapes were added, so they cost no more to draw.
  - Zumwalt: panelled composite tower with sensor openings, mooring ports, hull doors and plates, her name on the stern, and water streaks.
  - Yamato: oiled timber deck, doors, ladders, vents and pipes on the superstructure, cables and pipes along the hull, bolted turret roofs, and light rust and salt.
  - Virginia: a third sharper, with a patchy worn coating, cleats, lockers and drain slots.
  - RAH-66: olive finish as on the prototype, with fasteners, ribbed bay doors, more panel lines and metal-edged rotor blades.
  - Jet ski: ribbed and stitched seat, grip mats, storage lid and air vents.
  - Missiles, rockets, shells and torpedoes: twice as sharp, with access plates, screws, hoist bands and readable type numbers.

### Fixes
- The RAH-66's landing gear also comes down anywhere on a ship's deck, not only on the landing circle.
- The radar scope hides with the rest of the screen when you press F1.
- The Yamato's guns now fire with a flash, flame and a bank of smoke sized to the gun. Before, the smoke was too small to see from the crew's camera.
- The spray along a diving Virginia now shows from the crew's own camera, not only close up.
- Clicks, crosshairs and arrows no longer stop at the empty space around a ship.
- Ships cost the server much less to move.
- Radar screens are no longer mirrored left to right.
- The Zumwalt's missile defence no longer shoots at torpedoes under water.
- Ground vehicles can reverse off the helipad.
- The cloak and the stern door keep their state when the world is reloaded.
- The camera returns to normal after leaving a Zumwalt seat.
- A Virginia dropped into the water no longer sinks far below its ordered depth first.

### Zumwalt
- Boarding: right-click anywhere on the hull to board the ship; right-click a vehicle parked on the deck to board that vehicle instead.
- Helipad:
  - Any vehicle that stops on the helipad with its engine off is anchored to it and rides along with the ship. Ground vehicles are released when they start their engine; destroyed vehicles are released and fall.
  - A helicopter's landing gear comes down anywhere within 7 blocks of the pad and up to 8 blocks above it, and stays down there.
  - An anchored helicopter can spin its rotors up on the pad and is only released once it has enough lift to rise off it.
- Tomahawks launched from the ship climb away from it smoothly instead of jerking upward.
- Cheaper to build: 64 steel blocks (instead of 124) and 5 large battery packs (instead of 20 medium).
- New look:
  - Rebuilt deckhouse: a leaning, angled tower with a flat roof carrying the mast and antennas, a lower hangar block behind it, and a smoother bow below the waterline.
  - Retextured in light grey painted steel with subtle plate detail, bridge windows, the "1000" hull number on the bow, a red underside and bronze propellers. The main deck is unchanged.
  - Repainted helipad with a landing circle, deck lines and edge lights; helicopters now dock on the new circle, a few blocks further forward.

### RAH-66 Comanche
- Hydra rockets now launch slowly out of the pod and speed up, so you can see them leave it.
- The stub wings are now attached to the fuselage (there was a visible gap).
- The landing gear well no longer shows through the closed gear doors.
- Fixed a large dark wedge drawn from the canopy with shader packs such as BSL.

### Radar
- Both radar screens (RAH-66 and Zumwalt) are redesigned: a smooth round scope with range rings, bearing ticks, a heading mark and a fading sweep. Contacts show SBW's vehicle category symbols (helicopter, plane, ship...) instead of boxes, glowing red for aircraft and amber for ships.
- The Zumwalt's radar sweeps twice as fast as the RAH-66's.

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
