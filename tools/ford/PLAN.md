# Gerald R. Ford-class carrier: model notes and functionality plan

Built and in the game. The model notes below still hold; the functions are as decided and built, see "As built".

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

## As built

| Seat | Job |
|---|---|
| 1 | Helm, no weapons; G opens the hangar doors, B lowers the elevators |
| 2 | Weapons officer: ESSM (2 × 8) and RAM (2 × 21), locked air targets only |
| 3 | Air boss: Flight Deck screen |
| 4-6 | One Phalanx each: lock-on; automatic while the seat is empty |
| 7 / 8 | Mk 38 pair and .50 cal pair, port / starboard |

- **Parking:** six spots on the flight deck (`DeckPlan.SPOTS`), three of them on the raised elevators. No spot free: the
  aircraft stays, or becomes, a crate in the ship's storage.
- **Bringing one up:** crate, rolls out onto a lowered elevator, up, taxis to its spot. Orders wait in a queue for an elevator.
- **Take-off:** forward key in a parked airplane sends it to a free catapult by itself; jump launches it. One aircraft at a
  time on each pair of catapults. Helicopters lift off where they stand.
- **Landing:** low along the angled deck, the nearest wire takes it; left empty, it is towed to a spot or stored.
- **Who moves what:** the server owns each aircraft's phase (`FlightDeck`). Its pose follows from phase and age alone, so
  server and clients each pin the aircraft to the same place without sending positions.
- **Energy:** 120,000 per launch, reactors make 25,000 a tick; charging aircraft never takes the ship below a quarter.
- Not built: landing light, blast damage behind a launching jet, extra bow parking.

## Building

`python3 build_ford.py` writes the model, texture, animation and `gerald_r_ford.bbmodel`. `PREVIEW=1` writes to `out/`
instead; `OPEN=1` also raises the deflectors, lowers elevators 1 and 3 and opens the doors.

The vehicle data (boxes, seats, weapons) comes from `python3 update_data.py`.
