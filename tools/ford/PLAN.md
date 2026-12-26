# Gerald R. Ford-class carrier: model notes and functionality plan

The model is finished; nothing below is in the game yet.

## The model

Scale 1:1.5 like the other warships: 221 blocks long, 53 wide over the deck, 13 blocks from
the water to the flight deck, 8 blocks of draught. 4,019 polygons in 72 bones, one 4096×2048 texture.

| Part | Bones | Movement |
|---|---|---|
| Aircraft elevators (18 / 17 / 18 × 11.4 blocks) | `move_elevator1-3` | down 9.3 blocks to the hangar deck |
| Hangar doors | `move_hangarDoor1-3Fwd`, `…Aft` | slide apart, 17 blocks clear |
| Jet blast deflectors | `move_jbd1-4` | swing up 50° |
| Catapult shuttles | `move_shuttle1-4` | run 68-71 blocks along the strip |
| Arresting wires | `move_wire1-3L`, `…R` | two halves each, so they can stretch into a V at the hook |
| ESSM launchers, 2 × 8 cells | `move_essm1-2`, `move_essmLauncher1-2` | train / elevate |
| RAM launchers, 2 × 21 cells | `move_ram1-2`, `move_ramLauncher1-2` | train / elevate |
| Phalanx CIWS × 3 | `move_ciws1-3`, `move_ciwsGun`, `move_ciwsDome`, `move_ciwsBarrel` | train / elevate / spin |
| 25 mm Mk 38 × 4 | `move_mk381-4`, `move_mk38Gun1-4` | train / elevate / recoil |
| .50 cal M2 × 4 | `move_m21-4`, `move_m2Gun1-4` | train / elevate |
| Propellers × 4, rudders × 2, radars × 2 | `move_propeller1-4`, `move_rudderL/R`, `move_navRadar`, `move_searchRadar` | turn |

The hangar is a real room, 131 × 22 blocks and 6.8 high.

### Which aircraft fit

| Aircraft | Size, W × H × L (blocks) | Hangar and elevators |
|---|---|---|
| J-16 | 17.0 × 6.4 × 21.8 | yes, tail over the elevator's edge, as on the real ship |
| A-10 | 13.2 × 3.9 × 11.8 | yes |
| Ju 87 | 13 × about 7.6 × 11.1 | elevator yes, hangar no (6.8 high): it unpacks on the raised elevator |
| AH-64E, Bell 360, RAH-66 | 11 × 5.6 × 16 at most | yes |
| AH-6, Mi-28 | 5.3 × 5.0 × 15.7 at most | yes |
| B-52H, AC-130H | 56 blocks of wing | no: refused by the launch screen |

### Where the photos and the figures disagree

- Hangar deck: about 7.4 m above the water on photos, 6.0 m in the model, so that a J-16 clears the ceiling.
- Length and deck width: sources give 333-337 m and 77-78 m; the model follows the photos (about 332 m and 79 m).
- Height: 76 m is quoted; the mast top measures about 70 m above the water on photos.
- The four .50 cal positions can't be made out on any photo; they sit on the catwalks where crews would stand.
- Elevator, hangar and catapult sizes are measured from photos; no published figures were found.

## Seats

As on the other ships: main weapons with the driver, guns on the other seats.

| Seat | Job |
|---|---|
| 1 | Helm, ESSM (lock-on, long range), RAM (lock-on, short range) |
| 2 | Air boss: opens the flight deck screen, looks down on the deck from the island |
| 3 | Phalanx: all three mounts, the ones that can bear fire |
| 4 / 5 | Mk 38 pair, port / starboard |
| 6-9 | One .50 cal each |

The Phalanx fires at incoming missiles by itself while seat 3 is empty.

## Flight deck screen (seat 2)

Lists the aircraft crates in the ship's inventory, the parking spots, elevators and catapults.

1. **Choose a crate.** The aircraft appears on a lowered elevator inside the hangar, charged from the ship.
2. **Elevator up.** Doors open, the elevator rises about 5 seconds, the doors close behind it.
3. **Rest on deck.** It is held to the deck there, or sent on to a free spot, and turns and sails with the ship,
   using the anchoring the Zumwalt's helipad already has, widened from one aircraft to a list.
   Right-clicking it boards it, as now.
4. **Send to a catapult**, or **strike below**: back down the elevator and into a crate, with its damage,
   ammo and charge kept.

Spots checked against the deck plan: two large jets between the starboard elevators, one helicopter aft of the
island, and the three elevators. That is **six** with every catapult and the landing strip clear, and **nine** with three more
jets on the bow while catapults 1 and 2 are not in use.

## The magnetic catapults

1. Taxi slowly over a shuttle, or be sent there from the screen. The nose locks on and lines up with the strip.
2. The deflector rises behind the aircraft and the strip lights up from back to front as it charges.
3. The pilot goes to full throttle and presses jump. After a second's hum the shuttle goes.
4. **Constant pull all the way**, unlike steam: speed rises evenly to the end of the strip. As an example,
   68 blocks to 50 blocks/s (180 km/h) takes 2.7 seconds.
5. At the edge it lets go; the aircraft keeps the ship's own speed on top. The deflector drops, the shuttle runs back,
   and the catapult is ready again after about 10 seconds.

End speed is set per aircraft from the speed it needs to fly, so a light aircraft isn't torn off the deck.
Each launch costs ship energy. Anyone standing on the strip or behind the jet is pushed, and hurt.
Catapults 3 and 4 share the landing strip, so they are locked while an aircraft is on approach.

## Landing

Coming in over the stern along the angled strip, low and with the gear down, the hook catches one of the three wires. The wire
stretches into a V and stops the aircraft in about 35 blocks. Miss all three and there is still strip left
to go around. The landing light on the port side shows high, low or on path. Helicopters set down on any free spot.

## Things to solve

- **Solid hull with a hollow inside.** The deck, hangar and island need boxes that can be walked in; the moving
  elevators need boxes that carry what stands on them.
- **Size.** 14 chunks long: far ends can lie outside loaded chunks, so aircraft must be saved with the ship.
  Seven or more aircraft drawn at once also need checking for frame rate.
- **Controlled by the pilot's computer.** A flown aircraft's position belongs to its pilot's client. The catapult run
  has to be worked out there and confirmed by the server, or it will stutter online.

## Stages

1. Sailing ship: entity, solid hull and hangar, seats, radar, elevators and doors by hand.
2. Weapons and the automatic Phalanx.
3. Flight deck screen, elevators with aircraft, parking spots, strike below.
4. Catapults, deflectors, arresting wires, landing light.
5. Recipe, crate icon, sounds, balance, tests on both loaders, changelog and mod page.

## Choices to approve

| | Recommended | Alternative |
|---|---|---|
| Aircraft in the hangar | Stored as crates; only the one on the elevator is real. Light on the server. | All of them parked in the hangar for real. Better to look at, much heavier. |
| Reaching the catapult | Both: taxi yourself, or send it from the screen | Taxi only |
| Phalanx | One seat for all three | A seat each: 11 seats |
| Launch | Pilot presses jump | Air boss launches: more realistic, needs two players |

## Building

`python3 build_ford.py` writes the model, texture, animation and `gerald_r_ford.bbmodel`. `PREVIEW=1` writes to `out/`
instead; `OPEN=1` also raises the deflectors, lowers elevators 1 and 3 and opens the doors.
