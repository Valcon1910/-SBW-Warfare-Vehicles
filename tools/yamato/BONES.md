# Yamato model: bone reference

Generated from `src/main/resources/assets/warfare_vehicles/models/bedrock/vehicle/yamato.geo.json`
by `tools/yamato/build_yamato.py`. 304 bones, 13645 polygons, texture 2048 x 2048.

Pivots are given in the ship frame (metres): d aft of the bow's deck tip, h above the
waterline, w half-breadth (port positive). In model space: x = w * 10.667, y = (h + 0.3) * 10.667,
z = (d - 131.45) * 10.667 (bow toward -z). Bones prefixed `move_` are the animated ones.

| Bone | Parent | Pivot (d, h, w) | Polys | Controls |
|---|---|---|---|---|
| `root` | `` | (131.4, -0.3, 0.0) | 0 | Model root |
| `hull` | `root` | (131.4, -0.3, 0.0) | 1368 | Hull topsides above the waterline (static) |
| `hull_underwater` | `hull` | (131.4, -0.3, 0.0) | 1540 | Hull below the waterline: bulbous bow, bulge, run (static) |
| `hull_deckWood` | `hull` | (131.4, -0.3, 0.0) | 144 | Hinoki-planked main deck amidships (static) |
| `hull_deckFwd` | `hull` | (131.4, -0.3, 0.0) | 138 | Steel forecastle deck (static) |
| `hull_deckAft` | `hull` | (131.4, -0.3, 0.0) | 180 | Steel aircraft deck / quarterdeck (static) |
| `shafts` | `hull_underwater` | (131.4, -0.3, 0.0) | 160 | Four propeller shafts with bossings and A-brackets (static) |
| `hull_skeg` | `hull_underwater` | (131.4, -0.3, 0.0) | 31 | Centreline skeg under the run (static) |
| `hull_fittings` | `hull` | (131.4, -0.3, 0.0) | 620 | Windlasses, cables, hawse pipes, capstan, bollards (static) |
| `hull_crest` | `hull` | (131.4, -0.3, 0.0) | 30 | Gold Imperial chrysanthemum on the stem (static) |
| `anchor1` | `hull_fittings` | (131.4, -0.3, 0.0) | 24 | Anchor (static; 1-2 bow, 3 starboard quarter) |
| `anchor2` | `hull_fittings` | (131.4, -0.3, 0.0) | 24 | Anchor (static; 1-2 bow, 3 starboard quarter) |
| `anchor3` | `hull_fittings` | (131.4, -0.3, 0.0) | 24 | Anchor (static; 1-2 bow, 3 starboard quarter) |
| `move_propeller1` | `root` | (234.0, -8.4, 9.4) | 60 | Propeller 1: spins about the shaft axis (local Z); 1 port outer .. 4 starboard outer |
| `move_propeller2` | `root` | (245.0, -8.4, 4.4) | 60 | Propeller 2: spins about the shaft axis (local Z); 1 port outer .. 4 starboard outer |
| `move_propeller3` | `root` | (245.0, -8.4, -4.4) | 60 | Propeller 3: spins about the shaft axis (local Z); 1 port outer .. 4 starboard outer |
| `move_propeller4` | `root` | (234.0, -8.4, -9.4) | 60 | Propeller 4: spins about the shaft axis (local Z); 1 port outer .. 4 starboard outer |
| `move_rudderMain` | `root` | (250.0, -4.4, 0.0) | 20 | Main rudder: yaws about its stock |
| `move_rudderAux` | `root` | (236.5, -6.7, 0.0) | 20 | Auxiliary rudder (forward of the main): yaws about its stock |
| `mainBattery` | `root` | (0.0, 0.0, 0.0) | 0 | Group: main battery |
| `barbette1` | `mainBattery` | (78.9, 5.4, 0.0) | 20 | Barbette of main turret 1 (static) |
| `move_turret1` | `mainBattery` | (78.9, 5.7, 0.0) | 71 | Main turret 1: trains (yaw) about the barbette centre |
| `move_turret1Guns` | `move_turret1` | (74.9, 7.7, 0.0) | 78 | Main turret 1 guns: elevate together (pitch) at the trunnions; carries the blast bags |
| `turret1TubeL` | `move_turret1Guns` | (74.9, 7.7, 0.0) | 62 | Main turret 1 barrel L: recoils along the bore |
| `turret1FlareL` | `turret1TubeL` | (59.8, 7.7, -3.1) | 0 | Main turret 1 barrel L muzzle locator |
| `turret1TubeC` | `move_turret1Guns` | (74.9, 7.7, 0.0) | 62 | Main turret 1 barrel C: recoils along the bore |
| `turret1FlareC` | `turret1TubeC` | (59.8, 7.7, 0.0) | 0 | Main turret 1 barrel C muzzle locator |
| `turret1TubeR` | `move_turret1Guns` | (74.9, 7.7, 0.0) | 62 | Main turret 1 barrel R: recoils along the bore |
| `turret1FlareR` | `turret1TubeR` | (59.8, 7.7, 3.1) | 0 | Main turret 1 barrel R muzzle locator |
| `barbette2` | `mainBattery` | (101.6, 5.5, 0.0) | 20 | Barbette of main turret 2 (static) |
| `move_turret2` | `mainBattery` | (101.6, 8.6, 0.0) | 71 | Main turret 2: trains (yaw) about the barbette centre |
| `move_turret2Guns` | `move_turret2` | (97.6, 10.7, 0.0) | 78 | Main turret 2 guns: elevate together (pitch) at the trunnions; carries the blast bags |
| `turret2TubeL` | `move_turret2Guns` | (97.6, 10.7, 0.0) | 62 | Main turret 2 barrel L: recoils along the bore |
| `turret2FlareL` | `turret2TubeL` | (82.5, 10.7, -3.1) | 0 | Main turret 2 barrel L muzzle locator |
| `turret2TubeC` | `move_turret2Guns` | (97.6, 10.7, 0.0) | 62 | Main turret 2 barrel C: recoils along the bore |
| `turret2FlareC` | `turret2TubeC` | (82.5, 10.7, 0.0) | 0 | Main turret 2 barrel C muzzle locator |
| `turret2TubeR` | `move_turret2Guns` | (97.6, 10.7, 0.0) | 62 | Main turret 2 barrel R: recoils along the bore |
| `turret2FlareR` | `turret2TubeR` | (82.5, 10.7, 3.1) | 0 | Main turret 2 barrel R muzzle locator |
| `barbette3` | `mainBattery` | (196.0, 7.6, 0.0) | 20 | Barbette of main turret 3 (static) |
| `move_turret3` | `mainBattery` | (196.0, 7.5, 0.0) | 71 | Main turret 3: trains (yaw) about the barbette centre |
| `move_turret3Guns` | `move_turret3` | (200.0, 9.6, 0.0) | 78 | Main turret 3 guns: elevate together (pitch) at the trunnions; carries the blast bags |
| `turret3TubeL` | `move_turret3Guns` | (200.0, 9.6, 0.0) | 62 | Main turret 3 barrel L: recoils along the bore |
| `turret3FlareL` | `turret3TubeL` | (215.1, 9.6, 3.1) | 0 | Main turret 3 barrel L muzzle locator |
| `turret3TubeC` | `move_turret3Guns` | (200.0, 9.6, 0.0) | 62 | Main turret 3 barrel C: recoils along the bore |
| `turret3FlareC` | `turret3TubeC` | (215.1, 9.6, 0.0) | 0 | Main turret 3 barrel C muzzle locator |
| `turret3TubeR` | `move_turret3Guns` | (200.0, 9.6, 0.0) | 62 | Main turret 3 barrel R: recoils along the bore |
| `turret3FlareR` | `turret3TubeR` | (215.1, 9.6, -3.1) | 0 | Main turret 3 barrel R muzzle locator |
| `secondaryBattery` | `root` | (0.0, 0.0, 0.0) | 0 | Group: 15.5 cm secondary battery |
| `secPedestal1` | `secondaryBattery` | (118.3, 5.5, 0.0) | 60 | Pedestal under 15.5 cm turret 1 (static) |
| `move_sec1` | `secondaryBattery` | (118.3, 13.4, 0.0) | 58 | 15.5 cm turret 1: trains (yaw) |
| `move_sec1Guns` | `move_sec1` | (116.7, 14.9, 0.0) | 0 | 15.5 cm turret 1 guns: elevate (pitch) at the trunnions |
| `sec1TubeL` | `move_sec1Guns` | (116.7, 14.9, 0.0) | 28 | 15.5 cm turret 1 barrel L: recoils |
| `sec1FlareL` | `sec1TubeL` | (109.4, 14.9, -1.5) | 0 | 15.5 cm turret 1 barrel L muzzle locator |
| `sec1TubeC` | `move_sec1Guns` | (116.7, 14.9, 0.0) | 28 | 15.5 cm turret 1 barrel C: recoils |
| `sec1FlareC` | `sec1TubeC` | (109.4, 14.9, 0.0) | 0 | 15.5 cm turret 1 barrel C muzzle locator |
| `sec1TubeR` | `move_sec1Guns` | (116.7, 14.9, 0.0) | 28 | 15.5 cm turret 1 barrel R: recoils |
| `sec1FlareR` | `sec1TubeR` | (109.4, 14.9, 1.5) | 0 | 15.5 cm turret 1 barrel R muzzle locator |
| `secPedestal2` | `secondaryBattery` | (179.8, 7.3, 0.0) | 60 | Pedestal under 15.5 cm turret 2 (static) |
| `move_sec2` | `secondaryBattery` | (179.8, 12.7, 0.0) | 58 | 15.5 cm turret 2: trains (yaw) |
| `move_sec2Guns` | `move_sec2` | (181.4, 14.3, 0.0) | 0 | 15.5 cm turret 2 guns: elevate (pitch) at the trunnions |
| `sec2TubeL` | `move_sec2Guns` | (181.4, 14.3, 0.0) | 28 | 15.5 cm turret 2 barrel L: recoils |
| `sec2FlareL` | `sec2TubeL` | (188.7, 14.3, 1.5) | 0 | 15.5 cm turret 2 barrel L muzzle locator |
| `sec2TubeC` | `move_sec2Guns` | (181.4, 14.3, 0.0) | 28 | 15.5 cm turret 2 barrel C: recoils |
| `sec2FlareC` | `sec2TubeC` | (188.7, 14.3, 0.0) | 0 | 15.5 cm turret 2 barrel C muzzle locator |
| `sec2TubeR` | `move_sec2Guns` | (181.4, 14.3, 0.0) | 28 | 15.5 cm turret 2 barrel R: recoils |
| `sec2FlareR` | `sec2TubeR` | (188.7, 14.3, -1.5) | 0 | 15.5 cm turret 2 barrel R muzzle locator |
| `superstructure` | `root` | (0.0, 0.0, 0.0) | 0 | Group: superstructure |
| `deckhouse` | `superstructure` | (0.0, 0.0, 0.0) | 78 | Stepped deckhouses amidships and the 1944 AA crew shelters (static) |
| `tower` | `superstructure` | (0.0, 0.0, 0.0) | 256 | Tower bridge with platforms and Type 22 radars (static) |
| `move_director` | `tower` | (134.7, 34.8, 0.0) | 112 | Main battery director, 15 m rangefinder and Type 21 radar: trains (yaw) |
| `funnel` | `superstructure` | (0.0, 0.0, 0.0) | 328 | Funnel with base housing, grille cap and searchlight platforms (static) |
| `searchlights` | `funnel` | (0.0, 0.0, 0.0) | 256 | Eight 150 cm searchlights (static group) |
| `aftStructure` | `superstructure` | (0.0, 0.0, 0.0) | 82 | Aft director tower (static) |
| `move_directorAft` | `aftStructure` | (170.4, 23.4, 0.0) | 64 | Aft director and 10 m rangefinder: trains (yaw) |
| `mainmast` | `superstructure` | (0.0, 0.0, 0.0) | 88 | Mainmast, boom and Type 13 ladder antenna (static) |
| `aa127` | `root` | (0.0, 0.0, 0.0) | 0 | Group: 12.7 cm Type 89 twin mounts |
| `aa127P1Tub` | `aa127` | (159.1, 10.0, 12.7) | 26 | 12.7 cm mount P1 platform/tub (static) |
| `move_aa127P1` | `aa127` | (159.1, 10.0, 12.7) | 28 | 12.7 cm twin mount P1: trains (yaw)  [1-3 shielded, 4-6 open] |
| `move_aa127P1Guns` | `move_aa127P1` | (159.1, 11.6, 13.3) | 28 | 12.7 cm mount P1 guns: elevate (pitch) |
| `aa127P1FlareL` | `move_aa127P1Guns` | (158.6, 11.6, 17.1) | 0 | 12.7 cm mount P1 muzzle locator L |
| `aa127P1FlareR` | `move_aa127P1Guns` | (159.7, 11.6, 17.1) | 0 | 12.7 cm mount P1 muzzle locator R |
| `aa127P2Tub` | `aa127` | (148.5, 10.0, 11.0) | 26 | 12.7 cm mount P2 platform/tub (static) |
| `move_aa127P2` | `aa127` | (148.5, 10.0, 11.0) | 28 | 12.7 cm twin mount P2: trains (yaw)  [1-3 shielded, 4-6 open] |
| `move_aa127P2Guns` | `move_aa127P2` | (148.5, 11.6, 11.6) | 28 | 12.7 cm mount P2 guns: elevate (pitch) |
| `aa127P2FlareL` | `move_aa127P2Guns` | (148.0, 11.6, 15.4) | 0 | 12.7 cm mount P2 muzzle locator L |
| `aa127P2FlareR` | `move_aa127P2Guns` | (149.1, 11.6, 15.4) | 0 | 12.7 cm mount P2 muzzle locator R |
| `aa127P3Tub` | `aa127` | (137.1, 10.0, 11.4) | 26 | 12.7 cm mount P3 platform/tub (static) |
| `move_aa127P3` | `aa127` | (137.1, 10.0, 11.4) | 28 | 12.7 cm twin mount P3: trains (yaw)  [1-3 shielded, 4-6 open] |
| `move_aa127P3Guns` | `move_aa127P3` | (137.1, 11.6, 12.0) | 28 | 12.7 cm mount P3 guns: elevate (pitch) |
| `aa127P3FlareL` | `move_aa127P3Guns` | (136.5, 11.6, 15.8) | 0 | 12.7 cm mount P3 muzzle locator L |
| `aa127P3FlareR` | `move_aa127P3Guns` | (137.6, 11.6, 15.8) | 0 | 12.7 cm mount P3 muzzle locator R |
| `aa127P4Tub` | `aa127` | (161.4, 13.0, 6.9) | 68 | 12.7 cm mount P4 platform/tub (static) |
| `move_aa127P4` | `aa127` | (161.4, 13.0, 6.9) | 24 | 12.7 cm twin mount P4: trains (yaw)  [1-3 shielded, 4-6 open] |
| `move_aa127P4Guns` | `move_aa127P4` | (161.4, 14.6, 7.5) | 34 | 12.7 cm mount P4 guns: elevate (pitch) |
| `aa127P4FlareL` | `move_aa127P4Guns` | (160.8, 14.6, 11.3) | 0 | 12.7 cm mount P4 muzzle locator L |
| `aa127P4FlareR` | `move_aa127P4Guns` | (161.9, 14.6, 11.3) | 0 | 12.7 cm mount P4 muzzle locator R |
| `aa127P5Tub` | `aa127` | (153.4, 13.0, 7.7) | 68 | 12.7 cm mount P5 platform/tub (static) |
| `move_aa127P5` | `aa127` | (153.4, 13.0, 7.7) | 24 | 12.7 cm twin mount P5: trains (yaw)  [1-3 shielded, 4-6 open] |
| `move_aa127P5Guns` | `move_aa127P5` | (153.4, 14.6, 8.3) | 34 | 12.7 cm mount P5 guns: elevate (pitch) |
| `aa127P5FlareL` | `move_aa127P5Guns` | (152.9, 14.6, 12.1) | 0 | 12.7 cm mount P5 muzzle locator L |
| `aa127P5FlareR` | `move_aa127P5Guns` | (154.0, 14.6, 12.1) | 0 | 12.7 cm mount P5 muzzle locator R |
| `aa127P6Tub` | `aa127` | (143.2, 13.0, 7.7) | 68 | 12.7 cm mount P6 platform/tub (static) |
| `move_aa127P6` | `aa127` | (143.2, 13.0, 7.7) | 24 | 12.7 cm twin mount P6: trains (yaw)  [1-3 shielded, 4-6 open] |
| `move_aa127P6Guns` | `move_aa127P6` | (143.2, 14.6, 8.3) | 34 | 12.7 cm mount P6 guns: elevate (pitch) |
| `aa127P6FlareL` | `move_aa127P6Guns` | (142.6, 14.6, 12.1) | 0 | 12.7 cm mount P6 muzzle locator L |
| `aa127P6FlareR` | `move_aa127P6Guns` | (143.7, 14.6, 12.1) | 0 | 12.7 cm mount P6 muzzle locator R |
| `aa127S1Tub` | `aa127` | (159.1, 10.0, -12.7) | 26 | 12.7 cm mount S1 platform/tub (static) |
| `move_aa127S1` | `aa127` | (159.1, 10.0, -12.7) | 28 | 12.7 cm twin mount S1: trains (yaw)  [1-3 shielded, 4-6 open] |
| `move_aa127S1Guns` | `move_aa127S1` | (159.1, 11.6, -13.3) | 28 | 12.7 cm mount S1 guns: elevate (pitch) |
| `aa127S1FlareL` | `move_aa127S1Guns` | (159.7, 11.6, -17.1) | 0 | 12.7 cm mount S1 muzzle locator L |
| `aa127S1FlareR` | `move_aa127S1Guns` | (158.6, 11.6, -17.1) | 0 | 12.7 cm mount S1 muzzle locator R |
| `aa127S2Tub` | `aa127` | (148.5, 10.0, -11.0) | 26 | 12.7 cm mount S2 platform/tub (static) |
| `move_aa127S2` | `aa127` | (148.5, 10.0, -11.0) | 28 | 12.7 cm twin mount S2: trains (yaw)  [1-3 shielded, 4-6 open] |
| `move_aa127S2Guns` | `move_aa127S2` | (148.5, 11.6, -11.6) | 28 | 12.7 cm mount S2 guns: elevate (pitch) |
| `aa127S2FlareL` | `move_aa127S2Guns` | (149.1, 11.6, -15.4) | 0 | 12.7 cm mount S2 muzzle locator L |
| `aa127S2FlareR` | `move_aa127S2Guns` | (148.0, 11.6, -15.4) | 0 | 12.7 cm mount S2 muzzle locator R |
| `aa127S3Tub` | `aa127` | (137.1, 10.0, -11.4) | 26 | 12.7 cm mount S3 platform/tub (static) |
| `move_aa127S3` | `aa127` | (137.1, 10.0, -11.4) | 28 | 12.7 cm twin mount S3: trains (yaw)  [1-3 shielded, 4-6 open] |
| `move_aa127S3Guns` | `move_aa127S3` | (137.1, 11.6, -12.0) | 28 | 12.7 cm mount S3 guns: elevate (pitch) |
| `aa127S3FlareL` | `move_aa127S3Guns` | (137.6, 11.6, -15.8) | 0 | 12.7 cm mount S3 muzzle locator L |
| `aa127S3FlareR` | `move_aa127S3Guns` | (136.5, 11.6, -15.8) | 0 | 12.7 cm mount S3 muzzle locator R |
| `aa127S4Tub` | `aa127` | (161.4, 13.0, -6.9) | 68 | 12.7 cm mount S4 platform/tub (static) |
| `move_aa127S4` | `aa127` | (161.4, 13.0, -6.9) | 24 | 12.7 cm twin mount S4: trains (yaw)  [1-3 shielded, 4-6 open] |
| `move_aa127S4Guns` | `move_aa127S4` | (161.4, 14.6, -7.5) | 34 | 12.7 cm mount S4 guns: elevate (pitch) |
| `aa127S4FlareL` | `move_aa127S4Guns` | (161.9, 14.6, -11.3) | 0 | 12.7 cm mount S4 muzzle locator L |
| `aa127S4FlareR` | `move_aa127S4Guns` | (160.8, 14.6, -11.3) | 0 | 12.7 cm mount S4 muzzle locator R |
| `aa127S5Tub` | `aa127` | (153.4, 13.0, -7.7) | 68 | 12.7 cm mount S5 platform/tub (static) |
| `move_aa127S5` | `aa127` | (153.4, 13.0, -7.7) | 24 | 12.7 cm twin mount S5: trains (yaw)  [1-3 shielded, 4-6 open] |
| `move_aa127S5Guns` | `move_aa127S5` | (153.4, 14.6, -8.3) | 34 | 12.7 cm mount S5 guns: elevate (pitch) |
| `aa127S5FlareL` | `move_aa127S5Guns` | (154.0, 14.6, -12.1) | 0 | 12.7 cm mount S5 muzzle locator L |
| `aa127S5FlareR` | `move_aa127S5Guns` | (152.9, 14.6, -12.1) | 0 | 12.7 cm mount S5 muzzle locator R |
| `aa127S6Tub` | `aa127` | (143.2, 13.0, -7.7) | 68 | 12.7 cm mount S6 platform/tub (static) |
| `move_aa127S6` | `aa127` | (143.2, 13.0, -7.7) | 24 | 12.7 cm twin mount S6: trains (yaw)  [1-3 shielded, 4-6 open] |
| `move_aa127S6Guns` | `move_aa127S6` | (143.2, 14.6, -8.3) | 34 | 12.7 cm mount S6 guns: elevate (pitch) |
| `aa127S6FlareL` | `move_aa127S6Guns` | (143.7, 14.6, -12.1) | 0 | 12.7 cm mount S6 muzzle locator L |
| `aa127S6FlareR` | `move_aa127S6Guns` | (142.6, 14.6, -12.1) | 0 | 12.7 cm mount S6 muzzle locator R |
| `aa25` | `root` | (0.0, 0.0, 0.0) | 0 | Group: 25 mm Type 96 |
| `aa25Tubs` | `aa25` | (0.0, 0.0, 0.0) | 1760 | Tubs and octagonal splinter shields of the triple mounts (static) |
| `move_aa25_01` | `aa25` | (159.5, 7.4, 18.0) | 24 | 25 mm triple mount 01: trains (yaw); driven together with all triples |
| `move_aa25_01Guns` | `move_aa25_01` | (159.5, 8.5, 18.0) | 30 | 25 mm triple mount 01 guns: elevate (pitch) |
| `aa25_01Flare` | `move_aa25_01Guns` | (159.5, 8.5, 20.6) | 0 | 25 mm triple mount 01 muzzle locator |
| `move_aa25_02` | `aa25` | (153.8, 7.2, 18.0) | 24 | 25 mm triple mount 02: trains (yaw); driven together with all triples |
| `move_aa25_02Guns` | `move_aa25_02` | (153.8, 8.3, 18.0) | 30 | 25 mm triple mount 02 guns: elevate (pitch) |
| `aa25_02Flare` | `move_aa25_02Guns` | (153.8, 8.3, 20.6) | 0 | 25 mm triple mount 02 muzzle locator |
| `move_aa25_03` | `aa25` | (148.1, 6.9, 18.0) | 24 | 25 mm triple mount 03: trains (yaw); driven together with all triples |
| `move_aa25_03Guns` | `move_aa25_03` | (148.1, 8.0, 18.0) | 30 | 25 mm triple mount 03 guns: elevate (pitch) |
| `aa25_03Flare` | `move_aa25_03Guns` | (148.1, 8.1, 20.6) | 0 | 25 mm triple mount 03 muzzle locator |
| `move_aa25_04` | `aa25` | (142.5, 6.6, 18.0) | 24 | 25 mm triple mount 04: trains (yaw); driven together with all triples |
| `move_aa25_04Guns` | `move_aa25_04` | (142.5, 7.7, 18.0) | 30 | 25 mm triple mount 04 guns: elevate (pitch) |
| `aa25_04Flare` | `move_aa25_04Guns` | (142.5, 7.8, 20.6) | 0 | 25 mm triple mount 04 muzzle locator |
| `move_aa25_05` | `aa25` | (136.7, 6.3, 18.0) | 24 | 25 mm triple mount 05: trains (yaw); driven together with all triples |
| `move_aa25_05Guns` | `move_aa25_05` | (136.7, 7.4, 18.0) | 30 | 25 mm triple mount 05 guns: elevate (pitch) |
| `aa25_05Flare` | `move_aa25_05Guns` | (136.7, 7.4, 20.6) | 0 | 25 mm triple mount 05 muzzle locator |
| `move_aa25_06` | `aa25` | (164.3, 10.0, 14.7) | 18 | 25 mm triple mount 06: trains (yaw); driven together with all triples |
| `move_aa25_06Guns` | `move_aa25_06` | (164.3, 11.1, 14.7) | 30 | 25 mm triple mount 06 guns: elevate (pitch) |
| `aa25_06Flare` | `move_aa25_06Guns` | (164.3, 11.1, 17.3) | 0 | 25 mm triple mount 06 muzzle locator |
| `move_aa25_07` | `aa25` | (167.6, 10.0, 11.2) | 18 | 25 mm triple mount 07: trains (yaw); driven together with all triples |
| `move_aa25_07Guns` | `move_aa25_07` | (167.6, 11.1, 11.2) | 30 | 25 mm triple mount 07 guns: elevate (pitch) |
| `aa25_07Flare` | `move_aa25_07Guns` | (167.6, 11.1, 13.8) | 0 | 25 mm triple mount 07 muzzle locator |
| `move_aa25_08` | `aa25` | (169.5, 13.0, 6.9) | 18 | 25 mm triple mount 08: trains (yaw); driven together with all triples |
| `move_aa25_08Guns` | `move_aa25_08` | (169.5, 14.1, 6.9) | 30 | 25 mm triple mount 08 guns: elevate (pitch) |
| `aa25_08Flare` | `move_aa25_08Guns` | (169.5, 14.1, 9.5) | 0 | 25 mm triple mount 08 muzzle locator |
| `move_aa25_09` | `aa25` | (133.4, 10.0, 14.4) | 18 | 25 mm triple mount 09: trains (yaw); driven together with all triples |
| `move_aa25_09Guns` | `move_aa25_09` | (133.4, 11.1, 14.4) | 30 | 25 mm triple mount 09 guns: elevate (pitch) |
| `aa25_09Flare` | `move_aa25_09Guns` | (133.4, 11.1, 17.0) | 0 | 25 mm triple mount 09 muzzle locator |
| `move_aa25_10` | `aa25` | (131.1, 10.0, 10.7) | 18 | 25 mm triple mount 10: trains (yaw); driven together with all triples |
| `move_aa25_10Guns` | `move_aa25_10` | (131.1, 11.1, 10.7) | 30 | 25 mm triple mount 10 guns: elevate (pitch) |
| `aa25_10Flare` | `move_aa25_10Guns` | (131.1, 11.1, 13.3) | 0 | 25 mm triple mount 10 muzzle locator |
| `move_aa25_11` | `aa25` | (132.5, 13.0, 7.4) | 18 | 25 mm triple mount 11: trains (yaw); driven together with all triples |
| `move_aa25_11Guns` | `move_aa25_11` | (132.5, 14.1, 7.4) | 30 | 25 mm triple mount 11 guns: elevate (pitch) |
| `aa25_11Flare` | `move_aa25_11Guns` | (132.5, 14.1, 10.0) | 0 | 25 mm triple mount 11 muzzle locator |
| `move_aa25_12` | `aa25` | (129.3, 13.0, 4.8) | 18 | 25 mm triple mount 12: trains (yaw); driven together with all triples |
| `move_aa25_12Guns` | `move_aa25_12` | (129.3, 14.1, 4.8) | 30 | 25 mm triple mount 12 guns: elevate (pitch) |
| `aa25_12Flare` | `move_aa25_12Guns` | (129.3, 14.1, 7.4) | 0 | 25 mm triple mount 12 muzzle locator |
| `move_aa25_13` | `aa25` | (165.1, 17.0, 4.7) | 18 | 25 mm triple mount 13: trains (yaw); driven together with all triples |
| `move_aa25_13Guns` | `move_aa25_13` | (165.1, 18.1, 4.7) | 30 | 25 mm triple mount 13 guns: elevate (pitch) |
| `aa25_13Flare` | `move_aa25_13Guns` | (165.1, 18.1, 7.3) | 0 | 25 mm triple mount 13 muzzle locator |
| `move_aa25_14` | `aa25` | (173.9, 17.0, 2.5) | 18 | 25 mm triple mount 14: trains (yaw); driven together with all triples |
| `move_aa25_14Guns` | `move_aa25_14` | (173.9, 18.1, 2.5) | 30 | 25 mm triple mount 14 guns: elevate (pitch) |
| `aa25_14Flare` | `move_aa25_14Guns` | (173.9, 18.1, 5.1) | 0 | 25 mm triple mount 14 muzzle locator |
| `move_aa25_15` | `aa25` | (181.2, 7.6, 9.4) | 24 | 25 mm triple mount 15: trains (yaw); driven together with all triples |
| `move_aa25_15Guns` | `move_aa25_15` | (181.2, 8.7, 9.4) | 30 | 25 mm triple mount 15 guns: elevate (pitch) |
| `aa25_15Flare` | `move_aa25_15Guns` | (181.2, 8.7, 12.0) | 0 | 25 mm triple mount 15 muzzle locator |
| `move_aa25_16` | `aa25` | (175.4, 7.6, 10.6) | 24 | 25 mm triple mount 16: trains (yaw); driven together with all triples |
| `move_aa25_16Guns` | `move_aa25_16` | (175.4, 8.7, 10.6) | 30 | 25 mm triple mount 16 guns: elevate (pitch) |
| `aa25_16Flare` | `move_aa25_16Guns` | (175.4, 8.7, 13.2) | 0 | 25 mm triple mount 16 muzzle locator |
| `move_aa25_17` | `aa25` | (125.5, 6.0, 8.6) | 24 | 25 mm triple mount 17: trains (yaw); driven together with all triples |
| `move_aa25_17Guns` | `move_aa25_17` | (125.5, 7.1, 8.6) | 30 | 25 mm triple mount 17 guns: elevate (pitch) |
| `aa25_17Flare` | `move_aa25_17Guns` | (125.5, 7.1, 11.2) | 0 | 25 mm triple mount 17 muzzle locator |
| `move_aa25_18` | `aa25` | (203.2, 7.6, 9.5) | 24 | 25 mm triple mount 18: trains (yaw); driven together with all triples |
| `move_aa25_18Guns` | `move_aa25_18` | (203.2, 8.7, 9.5) | 30 | 25 mm triple mount 18 guns: elevate (pitch) |
| `aa25_18Flare` | `move_aa25_18Guns` | (203.2, 8.7, 12.1) | 0 | 25 mm triple mount 18 muzzle locator |
| `move_aa25_19` | `aa25` | (113.3, 5.7, 8.5) | 24 | 25 mm triple mount 19: trains (yaw); driven together with all triples |
| `move_aa25_19Guns` | `move_aa25_19` | (113.3, 6.8, 8.5) | 30 | 25 mm triple mount 19 guns: elevate (pitch) |
| `aa25_19Flare` | `move_aa25_19Guns` | (113.3, 6.8, 11.1) | 0 | 25 mm triple mount 19 muzzle locator |
| `move_aa25_20` | `aa25` | (95.4, 5.3, 11.1) | 24 | 25 mm triple mount 20: trains (yaw); driven together with all triples |
| `move_aa25_20Guns` | `move_aa25_20` | (95.4, 6.4, 11.1) | 30 | 25 mm triple mount 20 guns: elevate (pitch) |
| `aa25_20Flare` | `move_aa25_20Guns` | (95.4, 6.5, 13.7) | 0 | 25 mm triple mount 20 muzzle locator |
| `move_aa25_21` | `move_turret2` | (105.5, 12.9, 4.2) | 18 | 25 mm triple mount 21: trains (yaw); driven together with all triples |
| `move_aa25_21Guns` | `move_aa25_21` | (105.5, 14.0, 4.2) | 30 | 25 mm triple mount 21 guns: elevate (pitch) |
| `aa25_21Flare` | `move_aa25_21Guns` | (105.5, 14.0, 6.8) | 0 | 25 mm triple mount 21 muzzle locator |
| `move_aa25_22` | `move_turret3` | (192.4, 11.8, 4.1) | 18 | 25 mm triple mount 22: trains (yaw); driven together with all triples |
| `move_aa25_22Guns` | `move_aa25_22` | (192.4, 12.9, 4.1) | 30 | 25 mm triple mount 22 guns: elevate (pitch) |
| `aa25_22Flare` | `move_aa25_22Guns` | (192.4, 13.0, 6.7) | 0 | 25 mm triple mount 22 muzzle locator |
| `move_aa25_23` | `aa25` | (234.8, 7.5, 13.8) | 24 | 25 mm triple mount 23: trains (yaw); driven together with all triples |
| `move_aa25_23Guns` | `move_aa25_23` | (234.8, 8.6, 13.8) | 30 | 25 mm triple mount 23 guns: elevate (pitch) |
| `aa25_23Flare` | `move_aa25_23Guns` | (234.8, 8.7, 16.4) | 0 | 25 mm triple mount 23 muzzle locator |
| `move_aa25_24` | `aa25` | (228.5, 7.6, 14.4) | 24 | 25 mm triple mount 24: trains (yaw); driven together with all triples |
| `move_aa25_24Guns` | `move_aa25_24` | (228.5, 8.7, 14.4) | 30 | 25 mm triple mount 24 guns: elevate (pitch) |
| `aa25_24Flare` | `move_aa25_24Guns` | (228.5, 8.7, 17.0) | 0 | 25 mm triple mount 24 muzzle locator |
| `move_aa25_25` | `aa25` | (258.6, 5.1, 3.6) | 18 | 25 mm triple mount 25: trains (yaw); driven together with all triples |
| `move_aa25_25Guns` | `move_aa25_25` | (258.6, 6.2, 3.6) | 30 | 25 mm triple mount 25 guns: elevate (pitch) |
| `aa25_25Flare` | `move_aa25_25Guns` | (258.6, 6.2, 6.2) | 0 | 25 mm triple mount 25 muzzle locator |
| `move_aa25_26` | `aa25` | (159.5, 7.4, -18.0) | 24 | 25 mm triple mount 26: trains (yaw); driven together with all triples |
| `move_aa25_26Guns` | `move_aa25_26` | (159.5, 8.5, -18.0) | 30 | 25 mm triple mount 26 guns: elevate (pitch) |
| `aa25_26Flare` | `move_aa25_26Guns` | (159.5, 8.5, -20.6) | 0 | 25 mm triple mount 26 muzzle locator |
| `move_aa25_27` | `aa25` | (153.8, 7.2, -18.0) | 24 | 25 mm triple mount 27: trains (yaw); driven together with all triples |
| `move_aa25_27Guns` | `move_aa25_27` | (153.8, 8.3, -18.0) | 30 | 25 mm triple mount 27 guns: elevate (pitch) |
| `aa25_27Flare` | `move_aa25_27Guns` | (153.8, 8.3, -20.6) | 0 | 25 mm triple mount 27 muzzle locator |
| `move_aa25_28` | `aa25` | (148.1, 6.9, -18.0) | 24 | 25 mm triple mount 28: trains (yaw); driven together with all triples |
| `move_aa25_28Guns` | `move_aa25_28` | (148.1, 8.0, -18.0) | 30 | 25 mm triple mount 28 guns: elevate (pitch) |
| `aa25_28Flare` | `move_aa25_28Guns` | (148.1, 8.1, -20.6) | 0 | 25 mm triple mount 28 muzzle locator |
| `move_aa25_29` | `aa25` | (142.5, 6.6, -18.0) | 24 | 25 mm triple mount 29: trains (yaw); driven together with all triples |
| `move_aa25_29Guns` | `move_aa25_29` | (142.5, 7.7, -18.0) | 30 | 25 mm triple mount 29 guns: elevate (pitch) |
| `aa25_29Flare` | `move_aa25_29Guns` | (142.5, 7.8, -20.6) | 0 | 25 mm triple mount 29 muzzle locator |
| `move_aa25_30` | `aa25` | (136.7, 6.3, -18.0) | 24 | 25 mm triple mount 30: trains (yaw); driven together with all triples |
| `move_aa25_30Guns` | `move_aa25_30` | (136.7, 7.4, -18.0) | 30 | 25 mm triple mount 30 guns: elevate (pitch) |
| `aa25_30Flare` | `move_aa25_30Guns` | (136.7, 7.4, -20.6) | 0 | 25 mm triple mount 30 muzzle locator |
| `move_aa25_31` | `aa25` | (164.3, 10.0, -14.7) | 18 | 25 mm triple mount 31: trains (yaw); driven together with all triples |
| `move_aa25_31Guns` | `move_aa25_31` | (164.3, 11.1, -14.7) | 30 | 25 mm triple mount 31 guns: elevate (pitch) |
| `aa25_31Flare` | `move_aa25_31Guns` | (164.3, 11.1, -17.3) | 0 | 25 mm triple mount 31 muzzle locator |
| `move_aa25_32` | `aa25` | (167.6, 10.0, -11.2) | 18 | 25 mm triple mount 32: trains (yaw); driven together with all triples |
| `move_aa25_32Guns` | `move_aa25_32` | (167.6, 11.1, -11.2) | 30 | 25 mm triple mount 32 guns: elevate (pitch) |
| `aa25_32Flare` | `move_aa25_32Guns` | (167.6, 11.1, -13.8) | 0 | 25 mm triple mount 32 muzzle locator |
| `move_aa25_33` | `aa25` | (169.5, 13.0, -6.9) | 18 | 25 mm triple mount 33: trains (yaw); driven together with all triples |
| `move_aa25_33Guns` | `move_aa25_33` | (169.5, 14.1, -6.9) | 30 | 25 mm triple mount 33 guns: elevate (pitch) |
| `aa25_33Flare` | `move_aa25_33Guns` | (169.5, 14.1, -9.5) | 0 | 25 mm triple mount 33 muzzle locator |
| `move_aa25_34` | `aa25` | (133.4, 10.0, -14.4) | 18 | 25 mm triple mount 34: trains (yaw); driven together with all triples |
| `move_aa25_34Guns` | `move_aa25_34` | (133.4, 11.1, -14.4) | 30 | 25 mm triple mount 34 guns: elevate (pitch) |
| `aa25_34Flare` | `move_aa25_34Guns` | (133.4, 11.1, -17.0) | 0 | 25 mm triple mount 34 muzzle locator |
| `move_aa25_35` | `aa25` | (131.1, 10.0, -10.7) | 18 | 25 mm triple mount 35: trains (yaw); driven together with all triples |
| `move_aa25_35Guns` | `move_aa25_35` | (131.1, 11.1, -10.7) | 30 | 25 mm triple mount 35 guns: elevate (pitch) |
| `aa25_35Flare` | `move_aa25_35Guns` | (131.1, 11.1, -13.3) | 0 | 25 mm triple mount 35 muzzle locator |
| `move_aa25_36` | `aa25` | (132.5, 13.0, -7.4) | 18 | 25 mm triple mount 36: trains (yaw); driven together with all triples |
| `move_aa25_36Guns` | `move_aa25_36` | (132.5, 14.1, -7.4) | 30 | 25 mm triple mount 36 guns: elevate (pitch) |
| `aa25_36Flare` | `move_aa25_36Guns` | (132.5, 14.1, -10.0) | 0 | 25 mm triple mount 36 muzzle locator |
| `move_aa25_37` | `aa25` | (129.3, 13.0, -4.8) | 18 | 25 mm triple mount 37: trains (yaw); driven together with all triples |
| `move_aa25_37Guns` | `move_aa25_37` | (129.3, 14.1, -4.8) | 30 | 25 mm triple mount 37 guns: elevate (pitch) |
| `aa25_37Flare` | `move_aa25_37Guns` | (129.3, 14.1, -7.4) | 0 | 25 mm triple mount 37 muzzle locator |
| `move_aa25_38` | `aa25` | (165.1, 17.0, -4.7) | 18 | 25 mm triple mount 38: trains (yaw); driven together with all triples |
| `move_aa25_38Guns` | `move_aa25_38` | (165.1, 18.1, -4.7) | 30 | 25 mm triple mount 38 guns: elevate (pitch) |
| `aa25_38Flare` | `move_aa25_38Guns` | (165.1, 18.1, -7.3) | 0 | 25 mm triple mount 38 muzzle locator |
| `move_aa25_39` | `aa25` | (173.9, 17.0, -2.5) | 18 | 25 mm triple mount 39: trains (yaw); driven together with all triples |
| `move_aa25_39Guns` | `move_aa25_39` | (173.9, 18.1, -2.5) | 30 | 25 mm triple mount 39 guns: elevate (pitch) |
| `aa25_39Flare` | `move_aa25_39Guns` | (173.9, 18.1, -5.1) | 0 | 25 mm triple mount 39 muzzle locator |
| `move_aa25_40` | `aa25` | (181.2, 7.6, -9.4) | 24 | 25 mm triple mount 40: trains (yaw); driven together with all triples |
| `move_aa25_40Guns` | `move_aa25_40` | (181.2, 8.7, -9.4) | 30 | 25 mm triple mount 40 guns: elevate (pitch) |
| `aa25_40Flare` | `move_aa25_40Guns` | (181.2, 8.7, -12.0) | 0 | 25 mm triple mount 40 muzzle locator |
| `move_aa25_41` | `aa25` | (175.4, 7.6, -10.6) | 24 | 25 mm triple mount 41: trains (yaw); driven together with all triples |
| `move_aa25_41Guns` | `move_aa25_41` | (175.4, 8.7, -10.6) | 30 | 25 mm triple mount 41 guns: elevate (pitch) |
| `aa25_41Flare` | `move_aa25_41Guns` | (175.4, 8.7, -13.2) | 0 | 25 mm triple mount 41 muzzle locator |
| `move_aa25_42` | `aa25` | (125.5, 6.0, -8.6) | 24 | 25 mm triple mount 42: trains (yaw); driven together with all triples |
| `move_aa25_42Guns` | `move_aa25_42` | (125.5, 7.1, -8.6) | 30 | 25 mm triple mount 42 guns: elevate (pitch) |
| `aa25_42Flare` | `move_aa25_42Guns` | (125.5, 7.1, -11.2) | 0 | 25 mm triple mount 42 muzzle locator |
| `move_aa25_43` | `aa25` | (203.2, 7.6, -9.5) | 24 | 25 mm triple mount 43: trains (yaw); driven together with all triples |
| `move_aa25_43Guns` | `move_aa25_43` | (203.2, 8.7, -9.5) | 30 | 25 mm triple mount 43 guns: elevate (pitch) |
| `aa25_43Flare` | `move_aa25_43Guns` | (203.2, 8.7, -12.1) | 0 | 25 mm triple mount 43 muzzle locator |
| `move_aa25_44` | `aa25` | (113.3, 5.7, -8.5) | 24 | 25 mm triple mount 44: trains (yaw); driven together with all triples |
| `move_aa25_44Guns` | `move_aa25_44` | (113.3, 6.8, -8.5) | 30 | 25 mm triple mount 44 guns: elevate (pitch) |
| `aa25_44Flare` | `move_aa25_44Guns` | (113.3, 6.8, -11.1) | 0 | 25 mm triple mount 44 muzzle locator |
| `move_aa25_45` | `aa25` | (95.4, 5.3, -11.1) | 24 | 25 mm triple mount 45: trains (yaw); driven together with all triples |
| `move_aa25_45Guns` | `move_aa25_45` | (95.4, 6.4, -11.1) | 30 | 25 mm triple mount 45 guns: elevate (pitch) |
| `aa25_45Flare` | `move_aa25_45Guns` | (95.4, 6.5, -13.7) | 0 | 25 mm triple mount 45 muzzle locator |
| `move_aa25_46` | `move_turret2` | (105.5, 12.9, -4.2) | 18 | 25 mm triple mount 46: trains (yaw); driven together with all triples |
| `move_aa25_46Guns` | `move_aa25_46` | (105.5, 14.0, -4.2) | 30 | 25 mm triple mount 46 guns: elevate (pitch) |
| `aa25_46Flare` | `move_aa25_46Guns` | (105.5, 14.0, -6.8) | 0 | 25 mm triple mount 46 muzzle locator |
| `move_aa25_47` | `move_turret3` | (192.4, 11.8, -4.1) | 18 | 25 mm triple mount 47: trains (yaw); driven together with all triples |
| `move_aa25_47Guns` | `move_aa25_47` | (192.4, 12.9, -4.1) | 30 | 25 mm triple mount 47 guns: elevate (pitch) |
| `aa25_47Flare` | `move_aa25_47Guns` | (192.4, 13.0, -6.7) | 0 | 25 mm triple mount 47 muzzle locator |
| `move_aa25_48` | `aa25` | (234.8, 7.5, -13.8) | 24 | 25 mm triple mount 48: trains (yaw); driven together with all triples |
| `move_aa25_48Guns` | `move_aa25_48` | (234.8, 8.6, -13.8) | 30 | 25 mm triple mount 48 guns: elevate (pitch) |
| `aa25_48Flare` | `move_aa25_48Guns` | (234.8, 8.7, -16.4) | 0 | 25 mm triple mount 48 muzzle locator |
| `move_aa25_49` | `aa25` | (228.5, 7.6, -14.4) | 24 | 25 mm triple mount 49: trains (yaw); driven together with all triples |
| `move_aa25_49Guns` | `move_aa25_49` | (228.5, 8.7, -14.4) | 30 | 25 mm triple mount 49 guns: elevate (pitch) |
| `aa25_49Flare` | `move_aa25_49Guns` | (228.5, 8.7, -17.0) | 0 | 25 mm triple mount 49 muzzle locator |
| `move_aa25_50` | `aa25` | (258.6, 5.1, -3.6) | 18 | 25 mm triple mount 50: trains (yaw); driven together with all triples |
| `move_aa25_50Guns` | `move_aa25_50` | (258.6, 6.2, -3.6) | 30 | 25 mm triple mount 50 guns: elevate (pitch) |
| `aa25_50Flare` | `move_aa25_50Guns` | (258.6, 6.2, -6.2) | 0 | 25 mm triple mount 50 muzzle locator |
| `aa25Singles` | `aa25` | (0.0, 0.0, 0.0) | 288 | 12 single 25 mm mounts, simplified (static group) |
| `mg132` | `root` | (0.0, 0.0, 0.0) | 0 | Group: 13.2 mm Type 93 twin MGs |
| `move_mg132P` | `mg132` | (130.8, 22.3, 7.4) | 24 | 13.2 mm twin MG (P bridge wing): trains (yaw) |
| `move_mg132S` | `mg132` | (130.8, 22.3, -7.4) | 24 | 13.2 mm twin MG (S bridge wing): trains (yaw) |
| `aviation` | `root` | (0.0, 0.0, 0.0) | 0 | Group: aviation facilities |
| `craneAircraftBase` | `aviation` | (246.0, 6.5, 0.0) | 64 | Aircraft crane pedestal (static) |
| `move_craneAircraft` | `aviation` | (246.0, 9.1, 0.0) | 12 | Aircraft crane: slews (yaw) on its pedestal |
| `move_craneJib` | `move_craneAircraft` | (237.2, 11.1, 0.0) | 95 | Crane jib: luffs (pitch) at its heel |
| `catapultPTurntable` | `aviation` | (239.2, 7.4, 8.8) | 38 | Catapult turntable (P) (static) |
| `move_catapultP` | `aviation` | (239.2, 8.4, 8.8) | 17 | Catapult (P): trains (yaw) on its turntable; stowed fore-and-aft |
| `catapultSTurntable` | `aviation` | (239.2, 7.4, -8.8) | 38 | Catapult turntable (S) (static) |
| `move_catapultS` | `aviation` | (239.2, 8.4, -8.8) | 17 | Catapult (S): trains (yaw) on its turntable; stowed fore-and-aft |
| `hangarHatch` | `aviation` | (0.0, 0.0, 0.0) | 22 | Hangar hatch under the crane (static) |
| `aircraft` | `aviation` | (0.0, 0.0, 0.0) | 0 | Group: floatplanes (optional, hidden by animation.yamato.hide_aircraft) |
| `aircraftF1M` | `aircraft` | (245.2, 9.6, 8.8) | 75 | Mitsubishi F1M "Pete" on the port catapult (static) |
| `aircraftE13A` | `aircraft` | (245.2, 9.6, -8.8) | 71 | Aichi E13A "Jake" on the starboard catapult (static) |
