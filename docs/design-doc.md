# Fold-away CNC plasma cutter: design doc

*Copy of the design doc as of 24 Dec 2026. The machine has not been built yet.*

![The machine in CAD, open for cutting](images/machine.jpg)

## Summary

The machine is a cantilevered Cartesian plasma cutter mounted on its own slat table. A 42 in aluminum extrusion X beam along the table’s rear edge carries a rigid 32 in Y arm over a 24 × 24 in work area (23.2 in usable in Y with the current FluidNC settings). For storage the table and machine fold 90° on a rolling cart, to 42.4 × 22.9 × 39.4 in tall.

- **Architecture:** a single driven beam with a rigid one-sided arm, the same idea as the Langmuir CrossFire and portable industrial rail cutters. An earlier version folded the arm on a hinge at the carriage; it was dropped because hinge play is multiplied about 13 times at the torch. A SCARA arm was rejected for the same reason.
- **X axis:** both on-hand 1000 mm HGR20 rails, one on top of the beam and one on its front face, with all four HGH20CA blocks under an L-shaped carriage.
- **Y axis:** one purchased MGN15 rail on the upper side T-slot of a rigid aluminum extrusion arm, bolted on top of the X carriage.
- **Drives:** 9 mm timing belts on X and Y, a 6 mm GT2 belt on Z.
- **Motors:** the two on-hand NEMA 23s on X and Y; on-hand NEMA 17s on Z and the later tube rotator.
- **Build methods:** laser-cut steel, bent where that saves a weld, for everything structural or near the arc, printed parts for covers, clamps and brackets away from heat, and aluminum extrusion for the X beam and Y arm.
- **Plasma source:** a Hynade CUT60DN, a budget CNC-ready cutter with blowback (non-HF) start, used with its hand torch, cutting mild steel.

Dimensions, travel and accuracy figures in this doc are design estimates until the pen-plot tests confirm them.

## Goals and constraints

| Goal | Target |
| --- | --- |
| Work area | 24 × 24 in; smaller is acceptable |
| Floor space in use | A long, narrow cart carrying a welded slat table with the machine bolted to it; open slats, no water table |
| Storage | Rolls under the CNC router cart, whose opening is about 42 in tall × 36 in wide × 36 in deep (from memory; if anything bigger). Folded: 42.4 in long × 22.9 in deep × 39.4 in tall, so about 6.4 in of its length sticks out, which is acceptable |
| Part accuracy | Bolt holes within about ±0.010 to 0.020 in |
| Cutting speed | 300 in/min or more, enough for 16 ga at 45 A |
| Material | Mild steel, 16 ga to 1/4 in; brackets and small signs |
| Build methods | No lathe or mill. FDM prints within a 256 mm cube, SendCutSend laser-cut parts, MIG welding, hand and woodworking tools, a hobby CNC router |
| Scalability | X extends with bolt-on sections for long, narrow parts |
| Later add-on | Tube notching for round tube |

## Machine layout

The X beam runs along the table’s rear edge and stays put while the carriage runs along it. The Y arm sits on top of the carriage and points out over the slats, and the torch runs along the arm with its handle along X, cable end away from the Y carriage. For storage the whole table, machine included, turns 90° about a hinge near its balance point, 280 mm in front of the beam’s rear face, with the beam on top.

The plan and isometric views of the earlier folding-arm layout have been removed; new views will follow once the table frame is modeled.

## Axis rundown

All three axes are belt-driven on profile rails.

| Axis | Travel | Guidance | Drive | Motor |
| --- | --- | --- | --- | --- |
| X (beam) | 782 mm (30.8 in) available, 24 in used | 2 × HGR20 rail, 1000 mm, with 4 × HGH20CA blocks | 9 mm GT3 belt in an omega layout: anchored in printed blocks at both beam ends, wrapping a 20T pulley on the X motor between two smooth idlers that hang on the motor’s front screws | NEMA 23 |
| Y (rigid arm) | 609 mm (24.0 in) between hard stops; 590 mm (23.2 in) with the current FluidNC settings | 1 × MGN15 rail, 800 mm, with 2 × MGN15H blocks spaced 4 in or more | 9 mm GT3 open belt, about 1716 mm, both ends in the carriage clamp: motor hanging shaft-up behind the arm’s rear end, 20T idler pulley on bearings in a printed tip block; a bumper ear on that block is the hard stop | NEMA 23 |
| Z (torch) | 62 mm (2.4 in) | 1 × MGN9 rail, 200 mm, with 2 × MGN9H blocks; the lower block carries the torch and floats 3 mm to work the probe switch | 6 mm GT2 closed-loop belt, 300 mm, 20T pulley to 20T idler | NEMA 17 |
| A (tube rotator, phase 2) | Continuous | Tube rests on urethane rollers | 4:1 to 5:1 belt reduction to one driven roller shaft | NEMA 17 |

- Speed: a 20-tooth GT3 pulley moves 60 mm per revolution, so 300 in/min is about 130 rpm. No reduction is needed on X or Y. GT3 rather than GT2 because McMaster’s 9 mm GT2 drive pulleys only come with a 5 mm bore.
- **X layout:** the belt is a passive strip on the beam, so extending X only needs a longer belt.
- **Y layout:** the motor hangs shaft-up under a flat plate that lies on the arm root and overhangs about 60 mm past the arm’s rear end, so its mass sits over the X carriage and nothing sticks up above the arm. With the table folded the arm points down and the torch carriage rests on the far-end bumper.
- **No long lead screws:** they whip and need a bearing at each end, which blocks extending X.
- **Open loop:** the on-hand steppers run open loop; acceleration stays conservative and the pen-plot tests check for lost steps.

## Reused hardware

The on-hand rails and motors cover the whole X axis and every motor; the Z rail and blocks are also on hand, so the only linear guide to buy is for Y.

| Item | On hand | Used for | Notes |
| --- | --- | --- | --- |
| HGR20 rail, 1000 mm | 2 | X axis: top and front face of the beam | Expected M5 bolts on a 60 mm pitch; measure to confirm |
| HGH20CA block (narrow) | 4 | X carriage, two per rail | Expected 4 × M5 tapped holes spaced 32 mm across the rail and 36 mm along it, bolted from the plate side; measure to confirm |
| NEMA 23 stepper | 2 | X and Y | Model unknown. Identify by label, body length and winding resistance; start the drivers at about 2 A |
| NEMA 17 stepper | Several | Z and the tube rotator | From 3D printers |
| MGN9 rail, 200 mm, with block | 2 | Z axis: one rail, both blocks | GT2 pulleys and idlers are on hand too. Confirm the blocks are the long MGN9H type |
| FluidNC 6-pack controller board | 1 | Machine controller | With 2 input modules, 1 relay module and 4 stepper drivers. Board is 134 × 132 mm |
| Hynade CUT60DN plasma cutter | 1 | Plasma source | Hand torch; dry-contact CNC trigger port; arc-OK and arc voltage outputs |

With blocks at about 6 in centers, the X carriage spans roughly 9 in and leaves about 30 in of travel on a 1000 mm rail.

## Parts by how they are made

Cost decides the process. A part is 3D printed if it can be made strong and heat-tolerant enough; otherwise it is cut from flat stock (laser-cut steel, or aluminum on the CNC router at no cost); and it is bent only where a bend clearly earns its cost, by replacing a second part and a weld on a structural joint. Steel plate carries every structural joint and everything within about 6 in of the arc. The X beam and Y arm are aluminum extrusion, so rails and brackets bolt on with T-nuts and nothing on them is welded. Reused rails and motors are listed under Reused hardware.

### Laser cut (SendCutSend)

| Part | Qty | Material | Notes |
| --- | --- | --- | --- |
| X carriage plate | 1 | 3/16 in steel, one 90° bend | One-piece L, with two plain 4.5 mm holes in the top leg for the X limit switch stop and two M4 tapped holes (3.41 mm) at its rear edge for the X chain bracket. The top leg bolts to the two top-rail blocks and carries the X motor, the lead boom and the Y arm (three M8 holes on the carriage centreline, plus two slots for the side gusset’s tabs); the front leg bolts to the two front-rail blocks and takes the knee brace’s tab. Both legs have 5.5 mm holes on the HGH20CA’s M5 pattern (36 mm along the rail, 32 mm across), and the front leg runs down to the bottom of the blocks on the lower rail. Inside bend radius 0.125 in (SendCutSend’s for 3/16 in). The top leg is 3 mm wider than the front leg on the left, to leave 4.9 mm of steel beside the X motor holes |
| Arm knee brace | 1 | 3/16 in steel, one 90° bend | L under the arm, flush with its +X face. The 40 mm flange bolts into the arm’s bottom slot with two M8 screws; the web tapers from full height at the carriage plate’s front leg, where one tab passes through a slot and is welded, to nothing 150 mm out |
| Arm side gusset | 1 | 1/8 in steel | On the arm’s −X face; two tabs into the carriage plate’s top leg, welded; three M8 holes on the arm’s side slots |
| Y motor plate | 1 | 1/4 in aluminum, cut on the CNC router | Flat; lies on the arm root, bolted into its top slot with two M8 screws, and overhangs past the arm end where the motor hangs under it, bored for the motor pilot. Its front corner on the torch side is squared off to take the Y hard stop. The tip idler is a printed block instead of a plate |
| Y carriage plate | 1 | 3/16 in 5052 aluminum | Use the rev2 DXF, which adds two M3 tapped holes (2.6 mm) for the Y limit switch tab. Trimmed to the blocks, the belt clamp and the Z column: 177.4 × 195.5 mm, 217 g. Bolts to both MGN15 blocks with eight M3×8 flat-head screws (91294A128) in countersunk holes on the front (+X) face, flush so the Z rail can sit over two of them. SendCutSend taps nine M3 holes for the Z rail and countersinks those eight. Four plain 3.4 mm holes take the Z motor screws from behind, and a slot takes the Z idler. The DXF cut file is ready but drawn from the back, so the countersinks go on its bottom face. Hold the order until the rails, blocks and motor are measured |
| Spatter guards | 2 to 3 | 16 to 18 ga steel, bent | Shield the Z slide, Y carriage and belt |
| Work support frame and slats | 1 set | 1/8 to 3/16 in steel | The JEGS 555-81573 slat table top, bolted to the three cross tubes |
| X splice plates (phase 2) | 2 | 1/4 in steel | Join a beam extension |
| Tube rotator frame (phase 2) | 1 set | 3/16 in steel | Tab-and-slot side plates that carry the roller shafts |
| Hinge ear | 4 | 0.119 in steel | Flat, 93.5 × 132.5 mm. One 13.1 mm pivot hole and two 9.93 mm lock pin holes, 63.5 mm from the pivot and 90° apart. Welded to both sides of the two outer cross tubes with a 1/16 in gap |
| Caster plate | 4 | 0.119 in steel | Flat, 94 × 63 mm, four 9 mm holes on 74 × 44.4 mm. Welded under the ends of the feet, long side across the foot |
| Spark cover | 1 | 0.048 in steel | Flat, 31.5 × 9.8 in, front corners notched around the hinge ears, with a 45 mm cable hole beside the middle cross tube and five pairs of 3.5 × 8 mm cable tie slots. Tack welded across the cart’s top tubes to keep sparks and slag off the plasma cutter and plywood shelf |
| Spatter shield | 1 | 0.063 in 5052 aluminum, one 90° bend | L-shaped, 74 × 72 × 30 mm. The bottom plate surrounds the nozzle through a 36 mm hole and blocks sparks heading for the X and Y rails and belts. The back screws to the beam side of the torch bracket through two 3.4 × 13.4 mm slots, so the plate can sit 3 to 13 mm above the nozzle tip. Start at about 6 mm; lower protects better but catches tipped parts sooner. Check the 36 mm hole against the real torch before ordering. Inside bend radius 0.035 in. Wipe the rails, fit the rail hole caps, and keep a spare X belt |
| Front spark panel | 1 | 0.048 in steel | Flat, 31.4 × 18.0 in, top corners notched around the hinge ears. Tack welded to the front of the front posts and lower front rail, to shield the plasma cutter and electronics enclosure. The middle cross tube passes 3.4 mm from its top edge and from the spark cover’s front edge, so keep both edges flat |
| Cutter tray | 1 | 0.119 in steel | Flat, 8.6 × 10.6 in, about 1.5 lb. Sits on top of the left foot tube, notched around the front post, and is MIG welded to it. Carries the plasma cutter on its corner bumpers; the window clears the fan, air inlet, power switch, cord and CNC ports. Two slots take cable ties. Hold the order until the cutter is measured |
| Cutter tray rib | 2 | 0.119 in steel | Flat, identical. Tabbed into the tray’s front and rear edges and welded; stiffens the tray and keeps the cutter from sliding off |
| Cutter tray gusset | 2 | 0.119 in steel | Flat, identical. Tabbed up into the tray and welded to the outside of the foot tube |
| Strap plate | 1 | 0.119 in steel | Flat, 7.0 × 2.0 in, with two slots. MIG welded between the left legs, centered 9.6 in above the top of the foot tube; a 3/4 in cam-buckle strap goes through it and around the cutter, between the folded handle and the upper bumpers |

Tab-and-slot steel assemblies are MIG welded on the bench, then bolted to the machine. Flat aluminum plates in this list can be cut on the CNC router instead.

### 3D printed

ASA for machine parts, PLA for fit checks. Every part fits the 256 mm build volume and is designed to print without supports.

| Part | Notes |
| --- | --- |
| Belt clamps and tensioner bodies | Backed by a metal plate where they carry belt tension |
| Motor and pulley covers | Keep dross and fingers out of the belts |
| Cable clips and drag-chain brackets | Along the beam and arm |
| Limit switch mounts | ASA, three small parts plus the Y trip tab. X: the switch lies flat on a base on top of the beam, at the right end under the carriage plate, so it adds no height. A printed stop hangs from the plate (two M4×16) and presses the plunger straight in. X homes at its maximum. The stop presses the switch 3.5 mm by the hard stop, so it should trip about 2 mm before it. Home X slowly, and set the trip point by sliding the base along its T-slot. Check on the real switch that the plunger can move 3.5 mm without bottoming out. Y: a bracket under the arm near the tip, printed flange down, with ±2 mm slots; a ramped tab on the Y carriage plate (two M3×8 flat heads) presses the roller from the side. Y homes at its maximum, 9 to 11 mm before the hard stop |
| Electronics enclosure | On hand: ABS box, 461 × 320 × 160 mm outside, 410 × 310 × 150 mm inside, with a removable perforated plate (Amazon B0CBBXPCNM). It lies on its side at the right end of the cart shelf, door to the rear and hinged at the bottom, cable end toward the middle. Two identical printed ASA feet (print on their sides) hold it 32 mm up so the lower vents can breathe and the door can drop open 90°. Each foot takes two M5×30 through the shelf and one M5×25 through the box’s lower flange hole. It holds the 6-pack and the power supply. Measure the flange holes before printing the feet |
| Lead mast saddle | ASA, printed on its side. An arch with a 75 mm bend radius and a channel for the torch lead, held by two hook-and-loop ties through its windows. It sits loose on top of the mast tube so it can swivel |
| Lead mast socket | ASA, printed upright. Four M5×20 screws and T-nuts into both slots on the arm’s −X side. Holds the bottom 82 mm of the mast tube; a thumb screw in an M5 heat-set insert stops it rattling. It stays on the arm when folded. A 28 × 34 mm window lets the arm cables pass through |
| Rail end caps and wipers | Keep grit out of the blocks |
| Storage cradle | Optional: somewhere to keep the lead mast and the coiled torch lead while the table is folded. Not designed yet. No X travel lock is planned |
| Assembly jigs | Rail alignment and drill guides |
| Tube rotator roller hubs (phase 2) | Kept at least 4 in from the cut |
| X belt anchors (2) | ASA, printed top face down. Each is a solid corner bracket wrapping the beam’s top front edge. It is held by two M5×20 screws into the top T-slots and one into the upper front T-slot, so belt pull goes into the beam. The belt drops into an open-top toothed slot. On the right end, the housing holds a toothed slider. An M5×20 through the end wall threads into an M5 heat-set insert pressed into the slider’s far face, giving about 4 mm of tension travel. A loop on the housing’s outer end takes a cable tie for the X limit switch cable |
| Y tip end cap | ASA, one piece, printed top face down. It has a floor bolted into the arm’s top slot (two M8×16 + T-nuts), side walls, a top jaw, and an end plate covering the arm’s end face, so belt load goes into the extrusion end in compression. The tip idler is a generic GT3 toothed idler with built-in bearings, carried in double shear on an M5×30 axle bolt that cuts its own threads in a 4.9 mm hole, 12 mm deep with a 0.6 mm lead-in chamfer, in the floor; it goes in once, so no insert is needed. Printed bosses on both jaws clamp only the idler’s inner race. To assemble: slide the idler in through the open front, drop the bolt in from the top, and tighten. The bumper ear grows out of the +X wall; add a TPU pad to its front face. Belt tension is set at the carriage clamp |
| Y belt clamp and tensioner slider | ASA, printed on its +X face. Four M5×20 screws come from the Y carriage plate side into M5 heat-set inserts in the clamp; the plate is extended upward to take them. The motor-side belt end drops into an open-top toothed slot. The tip-side end sits in a toothed slider. An M5×40 (91290A196) from the −Z end pulls the slider through a heat-set insert in its front face, giving about 6 mm of travel. Three M4 heat-set inserts in its top hold the Y chain bridge. A nose on its beam end is the Y hard stop at that end: it meets the squared corner of the Y motor plate |
| Z carriage bracket | ASA, printed top face down, so the belt teeth stand up. Bolts to the upper MGN9H block, clamps the belt in a toothed slot, holds the probe switch, and has the 45° ledge the torch bracket rests on. A foot at its lower edge is the Z-down hard stop |
| Torch float bracket | ASA, printed ring down. A solid column on the lower MGN9H block and a 19 mm tall split ring with a 34.93 mm bore. Its 45° tab holds the spring plunger that presses the switch. The ring sits about 19 mm above the nozzle tip, so check it for heat on the first long cuts. A flat pad on the beam side takes the spatter shield, with two 2.6 mm holes for M3 screws threaded into the plastic |
| Z motor spacer | ASA, printed flat. A 21 mm thick U that stands the Z motor off the Y carriage plate. Four M3×30 screws from behind the plate clamp plate, spacer and motor together |
| E-stop mount | ASA, printed flat. Holds the E-stop on the outside of the cart’s top left tube, under the X beam and above the cutter, button facing left. Two M4×25 screws go through the box and mount into the tube; two M4×12 screws thread into the plastic |
| X chain shelves (5) | ASA, printed on the side, all identical. Bolted under the rear of the beam with two M5×20 screws and T-nuts each; the one at mid-beam also holds the chain’s fixed end |
| X chain carriage bracket | ASA, printed on the side. Two M4×10 screws into the rear edge of the X carriage plate. Three slots past the end of the chain take cable ties |
| Y chain shelves (4) | ASA, printed on the side, all identical. In the lower slot on the arm’s −X side, two M5×20 screws and T-nuts each; the one nearest the beam holds the chain’s fixed end |
| Y chain bridge | ASA, printed flat with the ribs up. Three M4×12 screws hold it on top of the Y belt clamp; it crosses over the belt to the chain and has two cable-tie slots |
| T-slot cable tie holders (11) | ASA, printed on the side. Drop into any T-slot, turn 90°, and thread a cable tie up to 0.14 in wide through the tunnel. No hardware. Print one first and try it in the slot; thickness is the parameter tslot\_clip\_t |
| Shelf cable tie pads (3) | ASA, printed flat. Two #8 wood screws each into the plywood shelf |
| Cutter board box (base and cap) | ASA, 98 × 64 × 28 mm. Base printed plate down, cap printed top face down, no supports. Four M3×25 screws into M3 heat-set inserts. VHB tape holds it to the cutter’s foot face. Measure the inserts before printing |

### Off the shelf (to buy)

| Part | Qty | Spec |
| --- | --- | --- |
| X beam | 1 | 80 × 80 mm aluminum extrusion, 42 in, with slot covers for the exposed slots |
| Y arm | 1 | 40 × 80 mm aluminum extrusion, about 32 in |
| Y rail and blocks | 1 rail, 2 blocks | MGN15, 800 mm, MGN15H blocks |
| Z belt | 1 | GT2, 6 mm × 300 mm closed loop (McMaster 7947K742) |
| Timing belt | 2 loops | GT3, 9 mm wide: two 2061 mm loops (McMaster 7947K828), one each for X and Y, both cut open |
| Pulleys and idlers | 2 pulleys, 3 idlers | 20T GT3 pulleys with a 1/4 in bore (3764N128) on both motors; a generic 20T GT3 bearing idler at the Y tip; smooth 9 mm idlers (3693N15) for the X omega. All are in the mounting hardware list |
| Stepper drivers | 4 | Four are on hand with the controller; buy external drivers only if the NEMA 23s need more current |
| Power supply | 1 | On hand: enclosed Mean Well style, rating unknown. Planning size 215 × 115 × 30 mm (LRS-200/350). Check its output voltage before connecting it: 6-pack boards before version 1.5 take 28 V at most, later ones 40 V |
| Casters, 5 in swivel, soft rubber | 4 | Two with brakes in front (McMaster 2370T43), two without in back (2370T15); 6-1/8 in mount height, 200 lb each |
| Floating-head parts | 1 set | Plunger microswitch (7193K104) and M4 spring plunger (2467A352) |
| Limit switches | 2 | LXW5-11Q2 roller plunger, on hand from the old plasma table. One each for X and Y; Z uses the probe switch |
| Drag chain | 2 | On hand. Beam: 15 × 50 mm inside, about 590 mm (20 links) of the 2 m piece, for the X, Y and Z motors, Y limit switch and probe. Arm: 15 × 30 mm inside, about 470 mm (16 links) of the 1 m piece, for the Z motor and probe. The torch lead stays out of both. Before printing the brackets, measure each chain’s outside size, link pitch, bend radius and end-tab holes; the model assumes 58 × 23 and 38 × 23 mm outside, a 28 mm bend radius and a 29 mm pitch |
| Fasteners | Assorted | See the mounting hardware list under Arm root and table fold. The 20 M3 T-nuts for the MGN15 rail are generic: order “M3 drop-in T-nut, 8 mm slot, 40 series” |
| Plasma cutter | 1 | On hand: Hynade CUT60DN with its IPT65 hand torch and 16 ft (5 m) lead |
| Urethane rollers (phase 2) | 4 | For the tube rotator |

### Fabricated in the shop (cut, drilled, MIG welded)

| Part | Stock | Notes |
| --- | --- | --- |
| Cart frame | 1.5 in square × 0.083 in steel tube, 18.4 ft (one 20 ft stick) | Cut 2 feet at 19.5 in, 2 front posts at 18.75 in, 2 rear posts at 17.25 in, 2 top sides at 8.5 in and 3 rails at 30.85 in (trim the rails to match the real cross tube spacing). In each front post, drill 5/8 in through for the hinge bushings and 25/64 in through for the lock pin. Tap four M6 holes for the rubber stops. About 28 lb |
| Cart shelf | 1/2 in plywood, 30-3/4 × 10 in | Holds the electronics enclosure; screws down to the two lower rails, under the steel spark cover. The plasma cutter is not on the shelf: it stands on its back end outside the left cart legs, under the X beam’s overhang, control panel up, so the torch lead goes straight up past the table’s left edge. It rests on a welded steel tray with a strap to the legs (see the laser-cut table) |
| Cross tubes (3) | 1.5 in square × 0.083 in steel tube, 28.5 in each; 3/8 × 1-1/2 in flat bar | Per tube: one 3 in pad under the beam and two 1-1/2 in pads under the table. Drill 9 mm holes for M8 and 0.344 in holes for 5/16 through the pad and top wall, and a 3/4 in access hole in the bottom wall below each. About 13 lb for all three |
| Torch lead mast | 1/2 in EMT conduit (0.706 in OD), cut to 24 in and deburred; from any hardware store | Drops into a printed socket on the arm’s −X side and lifts out before folding. It travels with the arm and holds the torch lead about 720 mm above the slats |

## Arm root and table fold

The Y arm is bolted rigidly to the X carriage, so the squareness between X and Y and the torch height over the slats are set once at assembly and travel with the table when it folds.

- **Arm root:** the arm’s bottom sits on the carriage plate’s top leg, starting 25 mm behind the carriage’s rear edge. Three M8 screws come up through the top leg into T-nuts in the arm’s bottom slot.
- **Knee brace:** a bent 3/16 in L under the arm, flush with its +X face. Its flange bolts into the arm’s bottom slot with two M8 screws, 160 and 230 mm out. Its web runs from y 106 at the carriage plate’s front leg, where a tab (y 110–140) passes through a slot and is welded, and tapers to nothing about 150 mm out. Its lowest edge over the table sits about 10 mm above 1/2 in material on the slats. It carries the arm’s sag load straight into the front leg and the lower rail.
- **Side gusset:** a 1/8 in plate on the arm’s −X face, tabbed into the top leg and welded, with three M8 screws into the arm’s side slots. It resists twist and side load. The +X face stays clear because the torch carriage passes over the root at the start of Y travel.
- **Arm orientation:** the 80 mm side is vertical, so the arm is stiffest against sag; side-to-side whip under X acceleration is the weaker direction but matters less at plasma accelerations.
- **Y park and hard stop:** a bumper at the far end of the arm is the Y hard stop. With the table folded the arm points down and the torch carriage rests on it.
- **Beam-to-table mount:** three welded cross tubes run front to back under the beam and the table, at x 201, 612 and 1023. Each is a 28.5 in length of 1.5 in square tube with three 3/8 in steel pads on top. Two M8 screws per tube go up into the beam’s bottom T-slots, and two 5/16 in bolts hold the table’s front and rear angles. The pads leave 5.4 mm under the X carriage’s front leg, which hangs below the beam. Clamp the tubes flat while welding, and shim under the beam to fine-tune height.
- **Table fold:** the machine turns on two 1/2 in bolts through the cart’s front posts, at z 280 (beam rear face = 0) and 28.6 mm below the cross tubes. That is within about 15 mm of the machine’s balance point, so it needs no fold-down legs and takes little effort to start. It wants to keep going once it tips, reaching about 30 lb at the table’s front edge at 90°. A 3/8 in pin in each hinge locks it open or folded, and four rubber stops, adjusted by screwing them in or out, take up the play. The slats sit 30.5 in off the floor.
- **Cart stability:** recalculated on 24 Dec 2026 from the CAD model, with the plasma cutter outside the left legs. Weights are estimates: about 210 lb in all, with 24 lb for the cutter. The frame needs no change. Lowest tipping angles, with the casters turned the worst way: open, 12° backward, 20° forward and 21° to the left; folded, 17° forward. Forward tipping stays at 16° or more all the way through the fold. With the weights and the cutter’s balance point varied by plausible amounts, backward stays above 10°. Pointing the rear casters out behind the cart raises it to about 19°, so do that before setting the brakes. Open, it takes about 180 lb straight down on the table’s front edge to tip it. If the wheels catch on something, a horizontal push of only about 35 lb near the top can tip it backward when open or forward when folded, so roll it end first and clear hoses and scrap from its path. Redo this if the cutter weighs more than 30 lb or the casters change.
- **No outrigger for now:** the arm’s end cap could later take a roller riding on the far frame tube if sag or bounce shows up in testing.

Mounting hardware, all modeled from McMaster-Carr CAD:

| Part | McMaster no. | Qty | Where |
| --- | --- | --- | --- |
| M5 × 10 mm socket head screw, black-oxide alloy steel | 91290A224 | 16 | HGH20CA blocks to the carriage plate |
| M5 × 20 mm socket head screw, black-oxide alloy steel | 91290A242 | 77 | HGR20 rails to the beam (34), X belt anchors (6), X tensioner (1), X motor rear (2), Y motor (4), Y belt clamp to the carriage plate (4), limit switch mounts (4), cable chain shelves (18), lead mast socket (4) |
| M5 drop-in spring-tab T-nut, 40 mm series | 5508N14 | 66 | HGR20 rails (34), X belt anchors (6) and X limit switch (2) in the beam’s slots; Y limit switch (2) in the arm’s bottom slot; cable chain shelves (18); lead mast socket (4) |
| M5 nylon-insert locknut, zinc-plated steel | 94645A102 | 16 | X motor (2 rear, 2 under the idlers), Y motor (4), Z idler (1), torch clamp (1), enclosure feet (6) |
| M8 × 16 mm socket head screw, black-oxide alloy steel | 91290A418 | 9 | Arm to the top leg (3), knee brace to the arm (2), Y motor plate to the arm (2), Y tip end cap to the arm (2) |
| M8 × 14 mm socket head screw, black-oxide alloy steel | 91290A417 | 3 | Side gusset to the arm |
| M8 drop-in spring-tab T-nut, 40 mm series | 5508N16 | 18 | Arm bottom and side slots (8), Y motor plate (2), Y tip end cap (2), beam to the cross tubes (6) |
| GT3 timing pulley, 20T, 9 mm belt, 1/4 in bore, aluminum | 3764N128 | 2 | X motor, Y motor |
| Smooth idler pulley, 9 mm belt, 5 mm bore | 3693N15 | 2 | X omega, on the back of the belt |
| GT3 timing belt loop, 9 mm × 2061 mm | 7947K828 | 2 | One each for X and Y, cut open (about 1112 mm between the X anchors; about 1716 mm for the Y belt plus clamp tails) |
| GT3 (3 mm pitch) toothed idler, 20T, 5 mm bore, 10 mm belt, built-in bearings, generic aluminum | Generic (Amazon); McMaster has no 3 mm-pitch toothed idler | 1 | Y tip end cap |
| M5 × 25 mm socket head screw, black-oxide alloy steel | 91290A252 | 3 | Torch clamp (1); enclosure flange to its feet (2) |
| M5 × 40 mm socket head screw, black-oxide alloy steel | 91290A196 | 3 | X motor front screws, which carry the idlers (2); Y belt tensioner (1) |
| Aluminum spacer, M5, 10 mm OD × 8 mm | 94669A077 | 3 | Between the top leg and the X idlers (2); on the Z idler axle, where it is the Z-down stop (1) |
| M5 heat-set insert, brass, 7 mm OD × 8 mm long (6.4 mm hole, 8.5 mm deep) | Generic (Amazon kit) | 7 | X tensioner slider (1), Y belt clamp (4), Y tensioner slider (1), lead mast socket (1) |
| M3 × 6 mm socket head screw, black-oxide alloy steel | 91290A111 | 9 | Z rail to the Y carriage plate; the rail hole over a bearing-block screw is left empty |
| M3 × 8 mm flat head screw, 90° | 91294A128 | 10 | Y carriage plate to the MGN15H blocks (8); Y limit switch tab (2) |
| M3 × 8 mm socket head screw, black-oxide alloy steel | 91290A113 | 8 | Z carriage bracket (4) and torch float bracket (4) to the MGN9H blocks |
| M3 × 30 mm button head screw, zinc-plated alloy steel | 91306A725 | 4 | Z motor, from behind the Y carriage plate through the spacer |
| M2 × 10 mm socket head screw | 91290A017 | 2 | Probe switch |
| M5 washer, 18-8 stainless | 93475A240 | 41 | Behind the Z idler (1); torch clamp, under the head and the nut (2); limit switch mounts (4); enclosure feet (12); cable chain shelves (18); lead mast socket (4) |
| Plunger microswitch, subminiature | 7193K104 | 1 | Torch height probe |
| Spring plunger, M4, acetal nose, threadlocker | 2467A352 | 1 | Presses the probe switch and absorbs its overtravel |
| GT2 closed-loop belt, 6 mm × 300 mm | 7947K742 | 1 | Z drive |
| GT2 pulley and toothed idler, 20T, 6 mm belt, 5 mm bore | 3684N12 and 3693N11 (models; parts on hand) | 1 each | Z drive |
| M8 × 25 mm socket head screw, black-oxide alloy steel | 91290A432 | 6 | Cross tubes to the beam |
| M8 washer, zinc-plated steel | 91166A270 | 12 | Two under each of those screw heads, so the screw tips stay 2 mm off the beam’s slot floor |
| 5/16″-18 × 1-1/4″ socket head screw, black-oxide alloy steel | 91251A585 | 6 | Cross tubes to the table angles |
| 5/16 in SAE washer, zinc-plated steel | 90126A030 | 28 | Both ends of the 5/16 in screws |
| 5/16″-18 nylon-insert locknut, zinc-plated steel | 90640A130 | 22 | On top of the table angles, between slats |
| 3/8 × 2 in quick-release lock pin, zinc-plated steel | 98320A380 | 2 | Lock the table open or folded, one per hinge |
| 5/16″-18 × 3/4″ socket head screw, black-oxide alloy steel | 91251A581 | 16 | Casters to the caster plates, with the 5/16 in washers and locknuts above |
| 1/2″-13 × 3″ hex head screw, grade 5 zinc-plated | 91247A724 | 2 | Fold hinge pivots |
| 1/2 in SAE washer, zinc-plated steel | 90126A033 | 4 | Fold hinge pivots, outside each ear |
| 1/2″-13 nylon-insert locknut | 97135A250 | 2 | Fold hinge pivots, snug but free to turn |
| Nylon flanged bushing, 1/2 in ID, 5/8 in OD, 1/16 in flange | 6389K623 | 4 | Both walls of each front post; the flange sets the ear gap |
| M6 threaded-stud rubber bumper, 3/8 in tall | 9541K82 | 4 | Fold stops: two on the top side tubes, two on the front posts |
| M5 × 30 mm socket head screw, black-oxide alloy steel | 91290A254 | 6 | Z idler axle (1), where a 40 mm screw would rub the Y arm; enclosure feet to the cart shelf (4); Y tip idler axle, threaded straight into the printed floor (1) |
| M4 × 30 mm socket head screw, black-oxide alloy steel | 91290A172 | 2 | Y limit switch to its bracket |
| M4 washer, 18-8 stainless | 93475A230 | 13 | Y limit switch, under the nuts (2); cable chain ends (8); Y chain bridge (3) |
| M4 nylon-insert locknut | 94645A101 | 10 | Y limit switch (2); cable chain ends (8) |
| M4 × 25 mm button head screw, 18-8 stainless | 92095A197 | 2 | X limit switch to its base, threading into the plastic |
| M4 × 16 mm button head screw, 18-8 stainless | 92095A194 | 10 | X limit switch stop, down through the X carriage plate into the plastic (2); cable chain ends (8) |
| M3 × 16 mm socket head screw, black-oxide alloy steel | 91290A120 | 20 | MGN15 rail to the arm’s upper side slot. Check one with the real T-nut: the tip stops 1.8 mm short of the slot floor |
| M3 drop-in T-nut, 8 mm slot, 40 series | Generic (Amazon) | 20 | MGN15 rail |
| M3 × 10 mm button head screw, 18-8 stainless | 92095A182 | 2 | Spatter shield to the torch bracket |
| M5 × 16 mm thumb screw, plastic knurled head | 96016A567 | 1 | Lead mast socket |
| M4 × 10 mm socket head screw, black-oxide alloy steel | 91290A144 | 2 | X chain bracket to the X carriage plate |
| M4 × 12 mm button head screw, 18-8 stainless | 92095A192 | 3 | Y chain bridge to the Y belt clamp |
| M4 heat-set insert, brass, 6 mm OD (5.6 mm hole) | Generic (Amazon kit) | 3 | Top of the Y belt clamp |

The MGN15 rail needs about 20 M3 T-nuts for the arm’s 8 mm slot; McMaster has none, so they come from another supplier.

The pulleys assume 1/4 in motor shafts, as on the NEMA 23 model. Confirm on the real motors; if they are 8 mm, the two motor pulleys need another supplier.

Open items on the drives: check the generic GT3 idler’s real dimensions against the Y tip end cap, and add a TPU pad to the Y bumper.

To fold:

1. Park the X carriage near the middle of the beam, about 320 mm (12-1/2 in) from its left hard stop, and the torch carriage against the far-end bumper. Loosen the thumb screw, lift the lead mast out of its socket and coil the torch lead.
2. Clear the slats.
3. Roll the cart clear of the router cart, because the machine swings up to 43.5 in high as it turns. Set the caster brakes and check that the X carriage is still 160 to 480 mm from its left hard stop, so the arm and the torch handle pass between the cart’s feet; outside that range they hit the feet or casters. Hold the table, pull both lock pins, turn it down onto the stops and put the pins back.

Acceptance target: under 0.005 in of tip deflection at 3 lbf of side load at the torch.

## Z axis and floating head

![Torch ring and spatter shield](images/torch-head.jpg)

The Z axis is built almost entirely from parts on hand. The torch rides a floating head, and the probe is a microswitch rather than ohmic contact. The stock IPT65 torch has no isolated shield cap, so ohmic sensing would put arc voltage and HF start noise on the controller. A floating head works on rusty or painted plate, and it also lets the torch lift when it hits a tipped-up part.

- **Mounting:** everything sits on the Y carriage plate, 3/16 in 5052 aluminum. The Z rail stands 45 mm from the carriage centre, over the second MGN15 block, on nine M3×6 screws in tapped holes. One rail hole is left empty because it falls on a bearing-block screw.
- **Guide:** an MGN9 rail, 200 mm (on hand), carrying two MGN9H blocks. The upper block is the Z carriage; the lower one carries the torch. The models are McMaster 7917N39 (195 mm rail) and 7917N15 (carriage), which have the same envelope as an MGN9H. Move the second block over from another 200 mm rail by butting the rail ends together.
- **Drive:** a NEMA 17 (on hand; McMaster 6627T91 model) in front of the plate, shaft pointing back at it, stood off by the printed 21 mm spacer. Four M3×30 screws run from behind the plate, through the spacer and 4.2 mm into the motor. A 20T pulley and 20T toothed idler carry a 6 mm × 300 mm closed GT2 belt. The idler turns on an M5×30 that slides in a slot to tension the belt. The Z carriage bracket grips one run of the belt in a toothed slot.
- **Torch:** held pointing down in a split ring 19 mm tall with a 34.93 mm bore, taken from the old mount. An M5×25 with two washers and a locknut pinches it. The nozzle tip sits about 19 mm below the ring.
- **Travel:** 62 mm. Machine Z0 is the top of the slats (y 82.55 in the model), and material sits on the slats. The nozzle goes from about 5 mm below Z0 to 57 mm above it. The torch centre reaches x 226–1004 and z 146–755; the slats span x 218–1007 and z 139–711, so all but 3 to 8 mm along three edges is within reach. Those are the hard stops. The FluidNC settings narrow it to about x 231–999 and z 152–742, which leaves 8 to 13 mm along those edges out of reach.
- **Float and probe:** a 45° tab on the torch bracket rests on a matching ledge on the Z carriage bracket. When the nozzle touches the plate the bracket lifts, and a spring plunger in the tab presses the microswitch after about 0.3 mm plus the switch’s own travel. The head can float 3 mm before a solid stop, so the switch never takes the load. The plunger adjusts from below with a 2 mm hex key.
- **Hard stops:** at the bottom, a foot on the Z carriage bracket lands on the aluminum spacer on the idler axle, just before the lower block reaches the end of the rail. At the top, the bracket meets the motor spacer. At the Y− end with Z low, the printed switch leg would reach the X carriage plate first, so set the Y− soft limit a few millimeters short or add a bumper.
- **Unpowered:** a direct belt does not hold position, so the torch slides down when the motors are disabled. Park Z low before powering off.
- **Assembly order:** fit the switch to the carriage bracket with a short 1.5 mm L-key. Bolt on the float bracket, then the carriage bracket. Fit the spring plunger last, from below.
- **Still to do:** test-print the ring on the real torch, check that the motor’s screw holes are at least 4.5 mm deep, model the torch above the ring, and route the torch lead and switch wire.

  Torch lead: about 2.2 m (7 ft) of lead is needed between the cutter and the torch to reach every corner, going over the mast. Tie the rest in a coil beside the cutter. The torch model is traced from photos, with the handle pointing right (+X), where it clears the Z motor through full travel. With X at its right end the handle and lead reach past the table edge during use. The ring still needs changing: as drawn it grips only about 3 mm of the handle and otherwise surrounds the tapered shield cup. It should move up about 16 mm and get thinner on the handle side, once the torch is measured.

## Wiring and electronics

![Electronics enclosure](images/enclosure.jpg)

The electronics sit on the enclosure’s removable plate: 6-pack and modules, power supply, and one DIN rail with the fuse, E-stop relay and terminals. Power enters low on the cable end; the eight signal and motor cables enter high on the same end.

### Power and E-stop

The E-stop cuts both motor power and the torch trigger. T numbers are the terminals listed below; dashed lines are K1's coil moving its contacts.

```mermaid
flowchart TD
  inlet["Power inlet<br/>switch and 6.3 A fuse"] --> psu["Power supply<br/>24 V out, set to 115 V in"] --> f1["Fuse F1, 8 A"]
  f1 --> rt1["Limiter RT1<br/>5 ohm, 8 A"]
  f1 --> c1
  subgraph station["E-stop station under the X beam"]
    c1["E-stop contact 1<br/>T1 in, T3 out"]
    c2["E-stop contact 2<br/>T6 in, T7 out"]
  end
  c1 --> coil["K1 coil<br/>A1 from T3, A2 to 0 V"]
  rt1 --> k1["K1 contact 1<br/>11 in (T2), 14 out"] --> vmot["6-pack VMot<br/>drivers and logic"]
  coil -.-> k1
  coil -.-> k2["K1 contact 2, 41 to 44<br/>tells FluidNC the E-stop is pressed"]
  relay["Relay module<br/>socket 3, GPIO 26"] --> c2 --> cutter["Cutter control port, pins 1 and 2<br/>through THC and cutter boards; returns through T8"]
  cutter --> relay
```

- **What the E-stop does:** contact 1 drops relay K1, which removes 24 V from the drivers and the board. Contact 2 opens the torch trigger directly, so the torch stops even if K1 or the relay module sticks.
- **After an E-stop:** twist to release, let the board restart, then home again. If the board is also on USB it stays awake, and K1’s second contact raises the alarm.
- **Limiter RT1:** the 6-pack has about 2,000 µF of capacitors. The limiter keeps that rush of current from welding K1’s contact.
- **Normally closed:** wire the limit switches and the probe normally closed, so a broken wire reads as a trip.

### Board connections

| 6-pack position | Pin | Wired to |
| --- | --- | --- |
| Input module 1 (socket 1), channel 1 | gpio.33 | X limit switch |
| Input module 1, channel 2 | gpio.32 | Y limit switch |
| Input module 1, channel 3 | gpio.35 | Free; arc OK moved to the THC board |
| Input module 1, channel 4 | gpio.34 | Z probe switch |
| Input module 2 (socket 2), channel 1 | gpio.2 | Leave empty (boot pin) |
| Input module 2, channel 2 | gpio.25 | K1 contact 2 (E-stop) |
| Input module 2, channel 3 | gpio.39 | Free, kept for a pause button |
| Input module 2, channel 4 | gpio.36 | Start button, optional |
| Relay module (socket 3) | gpio.26 | Torch loop, T6 and T8 |
| THC board (socket 4), pin 1 | gpio.14 | Arc OK |
| THC board, pin 2 | gpio.13 | Height control on or off |
| THC board, pin 3 | gpio.15 | Height control fault |
| THC board, pin 4 | gpio.12 | Leave empty (boot pin) |
| Driver 1, 2, 3 | i2so | X motor, Y motor, Z motor |
| Driver 4 | i2so | Spare: tube rotator |

The same map is in [firmware/config.yaml](../firmware/config.yaml), and the firmware tests check it.

Pins follow the 6-pack documentation and put the input modules in sockets 1 and 2 and the relay module in socket 3. Socket 3 is used for the torch because the board’s changelog mentions start-up pulses on the kind of pins that feed socket 5. FluidNC’s plasma mode fires the torch, waits for arc OK, and stops motion if the arc drops out; the firmware still labels it experimental.

### Terminals on the DIN rail

Numbered from the ground blocks toward the fuse.

| Terminal | Carries | From | To |
| --- | --- | --- | --- |
| Ground (2) | Protective earth | Inlet earth | Supply case, machine frame, cart, cable shields |
| T1 | 24 V after F1 | Fuse F1 | Limiter RT1, E-stop contact 1 |
| T2 | 24 V after RT1 | Limiter RT1 | K1 terminal 11 |
| T3 | E-stop contact 1 return | E-stop | K1 coil A1 |
| T4 | 0 V | Supply V− | 6-pack GND, T5 |
| T5 | 0 V | T4 | K1 coil A2 |
| T6 | Torch loop | Relay module NO | E-stop contact 2 |
| T7 | Torch loop | E-stop contact 2 return | THC board J3 pin 1, then Cat5 and the cutter board to cutter pin 1 |
| T8 | Torch loop | Cutter pin 2, through the cutter board and Cat5 to THC board J3 pin 2 | Relay module COM |

### Cables

| Cable | Wires | Route |
| --- | --- | --- |
| Mains cord | Standard C13 cord, 16 AWG or heavier | Inlet at the bottom of the cable end |
| X motor | 4 × 18 AWG, shielded | Hinge loop, beam chain |
| Y motor | 4 × 18 AWG, shielded | Hinge loop, beam chain, arm root |
| Z motor | 4 × 22 AWG, shielded | Hinge loop, beam chain, arm chain |
| X limit switch | 2 × 22 AWG, shielded | Hinge loop, right end of the beam (does not move) |
| Y limit switch | 2 × 22 AWG, shielded | Hinge loop, beam chain, along the arm |
| Z probe switch | 2 × 22 AWG, shielded | Hinge loop, beam chain, arm chain |
| Cutter control | Shielded Cat5 | Along the shelf to the cutter; stays on the cart |
| E-stop | 4 × 22 AWG | Along the cart’s top tube to the left end of the X beam; stays on the cart |

Hinge loop: from the fixed end of the X chain, the cables follow the middle cross tube to the hinge line and drop through the hole in the spark cover to the enclosure. Leave about 60 mm of slack there for folding. Use high-flex cable in the chains. Ground each shield at the enclosure end only, and keep these cables away from the torch lead and the work cable.

### Cable management

Fusion shows one colored tube per bundle (“Cable plan: …”), drawn to check room, not to size the cables. Leave the ties loose until the machine has moved through full travel and folded once.

| Run | Carries | Tie points |
| --- | --- | --- |
| Enclosure to hinge (blue) | X, Y and Z motors, both limit switches, probe | Under the spark cover, two pairs of tie slots, then up through the 45 mm hole |
| Hinge to X chain (blue) | Same | Two long ties around the middle cross tube, two twist-in holders under the beam, then into the fixed end of the X chain |
| X limit switch (yellow) | X limit switch | Three twist-in holders along the rear lower slot, one tie loop printed into the outside of the right belt tensioner housing |
| X chain to arm (green) | X and Y motors drop off here; Z motor, probe and Y limit switch carry on | Tie comb on the X chain bracket, then behind the Y motor to the arm |
| Along the arm (green) | Z motor, probe, Y limit switch | Three twist-in holders on the left side of the arm, through the window in the lead mast socket, into the Y chain |
| Y limit switch (yellow) | Y limit switch | Three twist-in holders in the arm’s bottom slot |
| Y chain to torch | Z motor, probe | Two tie slots on the Y chain bridge. Settle the last stretch with the Z parts; the probe wire needs a loop for 62 mm of Z travel |
| E-stop (red) | E-stop | Three pairs of tie slots in the spark cover, one tie around the left rear post |
| Cutter control (white) | Cutter control | Three printed pads screwed to the plywood shelf |

| Part | Source | Qty |
| --- | --- | --- |
| T-slot cable tie holder, twist-in | Printed ASA, on its side | 11 |
| Shelf cable tie pad, screwed down | Printed ASA, flat | 3 |
| #8 × 1/2 in wood screw, for the shelf pads | Hardware store | 6 |
| Cable ties, 8 in, 0.14 in wide or less, plus a few 14 in for around tubes | Hardware store | about 30 |

### Electrical parts

| Part | Source | Qty |
| --- | --- | --- |
| E-stop station, two NC contacts, turn to reset | McMaster 6785K24, about $92; a generic station with two NC contacts should be much cheaper | 1 |
| Cord grip for the E-stop, 1/2 NPT | McMaster 69915K54 | 1 |
| Relay K1, 24 V DC coil, two changeover contacts, with socket | McMaster 4144N122 | 1 |
| Fuse block for 1/4 × 1-1/4 in fuses, with 8 A fuse | McMaster 7641K36; fuse generic | 1 |
| Terminal block, 6 mm | McMaster 7641K51 | 8 |
| Ground terminal block | McMaster 7641K931 | 2 |
| Terminal end cover and end stops | McMaster 7641K31 (1), 7641K35 (2) | 3 |
| DIN rail, 35 mm × 6-7/8 in | McMaster 8961K102 | 1 |
| Power inlet with switch and fuse drawer, 6.3 A slow fuse | McMaster 5428N13; fuse generic | 1 |
| Cord grip, M16, for 4 to 10 mm cable | McMaster 7310K32 | 8 |
| Inrush limiter RT1, about 5 Ω cold, 8 A or more | Generic, not modeled | 1 |
| Board standoff, M3 × 15 mm nylon | McMaster 92319A342 | 4 |
| M3 × 8 and M3 × 10 socket head, for the standoffs | McMaster 91290A113, 91290A115 | 4 each |
| M4 × 10 socket head, for the supply | McMaster 91290A144 | 4 |
| M4 × 12 button head, for the DIN rail (2) and the E-stop mount (2) | McMaster 92095A192 | 4 |
| M4 × 25 button head, for the E-stop | McMaster 92095A197 | 2 |
| M4 locknut; M4 washer | McMaster 94645A101 (2), 93475A230 (6) | 8 |
| M3 × 12 flat head and M3 locknut, for the inlet | McMaster 91294A132, 90576A102 | 2 each |

The models are the manufacturers’ own CAD, with these exceptions. The two input modules and the relay module are built from Bart Dring’s board files, and the input modules’ green terminals are sized from a photo. The power supply is Mean Well’s LRS-350 model standing in for the one on hand.

### Holes to make

- **Enclosure, cable end:** eight 16.5 mm holes for the cord grips; a 27.8 × 47.2 mm cutout and two 3.4 mm holes for the power inlet.
- **Mounting plate:** four 3.4 mm holes for the board; six 4.5 mm holes for the supply and rail.
- **Slat table:** six 11/32 in (8.7 mm) holes through the bottom flanges of the front and rear angles, for the cross tubes. Clamp the table on the cross tubes and drill up through their holes, so everything lines up on the real table.
- **Cart top side tube:** two holes tapped M4 (3.3 mm drill), 61 mm apart, in the outer wall of the left tube, for the E-stop. Drill them through the printed mount.
- **X carriage plate:** two M4 tapped holes (3.41 mm) at the rear edge of the top leg, 64 mm apart, for the X chain bracket.
- **Spark cover:** one 45 mm hole beside the middle cross tube, near the hinge line, for the machine cables. Line it with edge trim.

### Check before power-on

- [ ] Power supply: read the label. The board takes 28 V at most before version 1.5, 40 V after. If the supply has a 115/230 V switch, set it to 115.
- [ ] Power supply mounting: the old supply bracket in the Plasma Table project has a 150 × 50 mm hole pattern, which matches the LRS-350. Confirm on the real supply.
- [ ] Board and module versions, and the driver type (this plan assumes plug-in drivers).
- [ ] Cutter control port, with a meter: that pins 1 and 2 only need a contact closure, and whether pins 3 and 4 are a dry contact. Do this before connecting either pair.
- [ ] Arc voltage port: leave it unconnected until the cutter board has passed its bench test and is closed in its box. Then connect it only to the cutter board’s 2-way terminal block (J1).
- [ ] E-stop test, torch disconnected: pressing it must kill the drivers and open the loop between T6 and T7.

## Torch height control board

Torch height control uses three small boards, and FluidNC runs unmodified. A cutter board taped to the plasma cutter measures the arc voltage and sends it as RS-485 data over a Cat5 cable. A THC board in module socket 4 runs the control loop. A Z interposer under the Z driver switches the step and direction signals. The control scheme follows [ESP32-THC](https://github.com/TomTF/thc), an open KiCad and firmware project for a FluidNC machine; that project passes its simulation tests but has not yet run on hardware.

Arc voltage stays at the cutter; only logic signals reach the enclosure.

```mermaid
flowchart TD
  subgraph cutter["CUT60DN cutter"]
    av["Arc voltage port"]
    ao["Arc OK contact"]
    ts["Torch start input"]
  end
  subgraph cb["Cutter board, taped to the cutter"]
    meas["Isolated measurement<br/>divider, processor, isolation"] --> drv["RS-485 driver<br/>readings with a checksum"]
    pass["Arc OK and torch start<br/>pass straight through"]
  end
  av --> meas
  ao --> pass
  pass --> ts
  cable["Shielded Cat5: RS-485 data, 5 V, arc OK, torch start"]
  drv --> cable
  pass <--> cable
  subgraph thc["THC board, 6-pack module socket 4"]
    opto["Arc OK optocoupler"]
    esp["ESP32: control loop, step counters, USB setup console"]
    tp["Torch start pass-through"]
  end
  cable <--> thc
  subgraph six["6-pack"]
    s4["Module socket 4"]
    rel["Relay module and E-stop"]
    zs["Z motor socket"]
  end
  opto -- arc OK --> s4
  s4 -- THC enable --> esp
  esp -- fault --> s4
  rel -- torch start --> tp
  zs -- "Z step, dir" --> inter["Z interposer<br/>step/dir switch, defaults to FluidNC"]
  zs -- "X, Y step" --> inter
  esp <--> inter
  inter -- "Z step, dir" --> zd["Z driver and motor"]
```

The cutter board is the only part that touches arc voltage, and its isolation barrier keeps everything in the enclosure at logic level. The THC board drives Z only during a cut; the rest of the time FluidNC’s Z steps pass straight through the interposer.

### Signals

The Cat5 cable’s four pairs carry RS-485 data, 5 V power, arc OK and torch start. Arc OK and torch start are plain wired circuits, not data, so the E-stop contact still opens the torch trigger directly.

| Signal | From → to | Connection | Notes |
| --- | --- | --- | --- |
| Arc voltage | Cutter 2-pin port → cutter board | Short lead at the cutter | The port carries the full arc voltage, about 300 V with no arc. It goes no further than the cutter board |
| Arc voltage readings | Cutter board → THC board | Cat5 pair 1, RS-485 | A stream of readings, each with a checksum. The THC board freezes height if they stop |
| 5 V power | THC board → cutter board | Cat5 pair 2 | From module socket 4 |
| Arc OK | Cutter 4-pin port → cutter board → THC board → FluidNC | Cat5 pair 3; socket 4 pin 1 (gpio.14) | Passes through the cutter board. An optocoupler on the THC board feeds the ESP32 and FluidNC, which frees the input-module channel planned for it |
| Torch start | Relay module and E-stop contact → THC board terminals → cutter board → cutter 4-pin port | Cat5 pair 4 | Passes through both boards untouched |
| Z step and direction | 6-pack Z motor socket → interposer switch → Z driver | Motor socket pins | The switch selects FluidNC whenever the ESP32 is off, resetting or faulted |
| Z enable, motor coils, motor power | 6-pack Z motor socket → Z driver | Straight through the interposer | The Z driver plugs into a socket on top of the interposer |
| Interposer link | THC board ↔ interposer | 9-wire cable between 1 × 9 headers, pin 1 to pin 1 | FluidNC’s Z step and direction for counting, the THC board’s own step and direction, switch select and its read-back |
| X step, Y step | 6-pack X and Y motor sockets → interposer → THC board | Two jumper wires (see open items) | Counted to measure XY speed for the corner hold |
| THC enable | FluidNC user output 0 (`M62 P0` on, `M63 P0` off) → THC board | Socket 4 pin 2 (gpio.13) |  |
| THC fault | THC board → FluidNC | Socket 4 pin 3 (gpio.15) | Uses FluidNC’s safety-door input, so a THC fault stops the motors and turns the torch off. A feed hold would leave the arc burning in one spot |
| Socket 4 pin 4 | Unconnected | gpio.12 | It sets the ESP32’s boot mode |
| Setup and status | THC board ↔ PC | USB serial console; a Wi-Fi page is not written yet | Target voltage, tuning values, live arc voltage |

### Behavior

The board only moves Z while the arc is on and height control is enabled. The states and starting values come from the reference project and get tuned on the machine.

- **Pass-through:** the default. FluidNC’s Z steps go straight to the driver, and the board only counts them.
- **Active:** starts after `M62 P0`, arc OK and a short settling delay. The board takes over Z and moves it to hold the arc voltage at the target, within about 8 mm up and 3 mm down of the cut’s starting height.
- **Target voltage:** sampled just after the pierce, at the probed cut height, so no cut chart is needed. A fixed target can be set on the USB console instead.
- **Hold:** height freezes when XY speed drops at a corner, when the voltage jumps (crossing a kerf), when the voltage leaves its valid range, or when readings from the cutter board stop or fail their checksum.
- **Hand-back:** after arc off, a lowered torch is raised at once. A raised torch stays put, and the board absorbs that many of FluidNC’s next upward steps. FluidNC’s Z position stays true either way. The G-code must raise Z more than 8 mm after each cut before it lowers or probes; lowering first is a fault.
- **Fault:** a hung processor, a switch that reads back wrong, an impossible step count, or lowering Z too soon after a cut returns Z to FluidNC and raises the fault line.

`M62` and `M63` wait for buffered motion to finish, so they go at the pierce and after `M5`, never mid-cut. Corner holds therefore rely on the X and Y step counts.

### Board rules and main parts

The board is drawn in KiCad and laid out for JLCPCB’s lowest-cost options.

- All three boards and the bench fixture are two layers, each well under 100 × 100 mm, on JLCPCB’s standard stackup and design rules, and ordered together.
- Surface-mount parts on one side only, assembled by JLCPCB. Every JLCPCB-placed part is on its basic or no-fee preferred list, so neither assembled board carries an extended-part fee.
- Pin headers, sockets, screw terminals, the isolated supply, the fuse and the two processor boards are hand-soldered. The Z interposer is hand-soldered throughout, in 0805 parts, because its six small parts do not justify an assembly fee.
- On the cutter board, the divider and processor sit on the arc side of an isolation barrier. At least 6 mm of bare board separates the two sides. Only power and data cross it.
- The cutter board lives in a printed ASA box, 98 × 64 × 28 mm, held to the cutter’s foot face with VHB tape. Both cutter cables enter on one side and the Cat5 leaves on the other. The 2-way terminal block carries arc voltage, so never swap it with the 4-way one.
- The cutter board has four test points for the bench, used only with the cutter unplugged. TP1 and TP2 take a 0 to 2.5 V signal generator in place of the divided arc voltage; TP3 and TP4 show the serial data on a scope. The steps are in the [board README](../pcb/README.md).
- A fourth board, the fake cutter, tests the whole chain on the bench with no arc. Its own ESP32 watches the torch start loop, closes the arc OK contact, feeds a pretend arc voltage into TP1 and TP2, and counts the Z steps at a 3-pin header on the interposer (J7), so the pretend voltage follows the torch height. A laptop script runs FluidNC and checks each link, up to a pretend cut over a plate that waves up and down. It joins both sides of the isolation barrier, so it is used only with the plasma cutter unplugged from the cutter board. Wiring and steps are in the board README; the firmware and script are in thc-firmware.
- The 6-pack’s Vcc jumper stays at 3.3 V, so the interposer’s switch runs at the ESP32’s level.

| Board | Function | Part | Notes |
| --- | --- | --- | --- |
| Cutter board | Arc voltage divider | Ten 100 kΩ 1206 resistors, five in each lead, over 8.2 kΩ | About 123:1, so 300 V reads 2.44 V at 0.3 mA |
| Cutter board | Measurement | Raspberry Pi Pico, on hand | Soldered on the arc side and powered from the isolated 5 V. Its 12-bit converter is averaged over 512 samples per reading. The converter has a known flaw at a few fixed values, and the divider puts them away from the usual cutting voltages (see the firmware README). Runs its own short Rust firmware, flashed over USB; never connect USB with the cutter powered |
| Cutter board | Isolation | H0505S-1WR3 isolated supply (C7500943, rated 6,000 V DC) and an LTV-817S optocoupler (C109227) | Only these two parts bridge the barrier. A 470 Ω load resistor keeps the supply above its 20 mA minimum load. The optocoupler limits the link to 9600 baud. The firmware sends 200 readings a second, with a short gap between them so a receiver can find the start of each one |
| Cutter board | Data link | SP3485 transceiver (C8963), RJ45 jack | Sends only |
| THC board | Processor | 38-pin ESP32 DevKitC dev board (original ESP32, WROOM type), on hand | Plugs into sockets on the THC board and flashes over its own USB port. Two hole rows per side accept 0.9, 1.0 or 1.1 in row spacing. Hardware pulse counters for the Z, X and Y steps. Needs chip revision 3.0 or newer |
| THC board | Data link | SP3485 transceiver (C8963), 8-way screw terminal | Receives only, with termination and idle bias. Terminal numbers match the RJ45 pins of the enclosure’s keystone jack |
| THC board | Arc OK input | ICPL-356 optocoupler (C42432283) | A 5 mA loop through the cutter’s contact |
| Z interposer | Step and direction switch | 74HC157, C5609, hand-soldered | Pulled to the FluidNC side by a resistor |

JLCPCB places the surface-mount parts on the cutter board and THC board; each assembled design costs about $10 in setup and stencil fees before parts. Every part it places is on its basic or no-fee list. The isolated supply, RJ45 jack, fuse, terminals, headers and the interposer’s parts are bought separately from LCSC, for about $15 before shipping. Every part has an order number in the parts lists.

Each number below was matched to its JLCPCB part page for value, rating and package on 23 Dec 2026. Check stock again when ordering.

| Part | JLCPCB number | Used on |
| --- | --- | --- |
| 47 nF 50 V, 0603 | [C1622](https://jlcpcb.com/partdetail/C1622) | Cutter |
| 100 nF 50 V, 0603 | [C14663](https://jlcpcb.com/partdetail/C14663) | Cutter, THC |
| 10 µF 25 V, 0805 | [C15850](https://jlcpcb.com/partdetail/C15850) | Cutter, THC |
| 22 µF 25 V, 0805 | [C45783](https://jlcpcb.com/partdetail/C45783) | Cutter |
| 100 Ω, 0603 | [C22775](https://jlcpcb.com/partdetail/C22775) | THC |
| 120 Ω, 0603 | [C22787](https://jlcpcb.com/partdetail/C22787) | THC |
| 330 Ω, 0603 | [C23138](https://jlcpcb.com/partdetail/C23138) | Cutter |
| 470 Ω, 0603 | [C23179](https://jlcpcb.com/partdetail/C23179) | Cutter |
| 680 Ω, 0603 | [C23228](https://jlcpcb.com/partdetail/C23228) | THC |
| 1 kΩ, 0603 | [C21190](https://jlcpcb.com/partdetail/C21190) | Cutter, THC |
| 2.2 kΩ, 0603 | [C4190](https://jlcpcb.com/partdetail/C4190) | THC |
| 4.7 kΩ, 0603 | [C23162](https://jlcpcb.com/partdetail/C23162) | THC |
| 8.2 kΩ, 0603 | [C25981](https://jlcpcb.com/partdetail/C25981) | Cutter |
| 10 kΩ, 0603 | [C25804](https://jlcpcb.com/partdetail/C25804) | Cutter, THC |
| 100 kΩ 200 V, 1206 | [C17900](https://jlcpcb.com/partdetail/C17900) | Cutter |
| BAV99 clamp diode | [C2500](https://jlcpcb.com/partdetail/C2500) | Cutter |
| B5819W Schottky diode | [C8598](https://jlcpcb.com/partdetail/C8598) | Cutter, THC |
| Red LED, 0603 | [C2286](https://jlcpcb.com/partdetail/C2286) | Cutter, THC |
| AMS1117-3.3 regulator | [C6186](https://jlcpcb.com/partdetail/C6186) | Cutter |
| SP3485EN RS-485 transceiver | [C8963](https://jlcpcb.com/partdetail/C8963) | Cutter, THC |
| ICPL-356-50CEAXW optocoupler | [C42432283](https://jlcpcb.com/partdetail/C42432283) | THC |
| LTV-817S-TA1-C optocoupler | C109227 | Cutter |

### Schematics and fit

All three boards are drawn and laid out as KiCad projects, which are in [pcb/](../pcb/). Each schematic and layout matches its intended connection list, and KiCad’s design rule check shows only intended part overlaps. KiCad’s electrical rules check passes on all three. GitHub repeats these checks whenever a board changes.

| Board | Size | Mounting |
| --- | --- | --- |
| Cutter board (rev G) | 91 × 57 mm | Four M3×25 screws (91290A125) clamp the board between the box’s base and cap, into heat-set inserts |
| THC board (rev F) | 44.5 × 72.5 mm | Plugs into module socket 4 and screws to the slot 4 post of the 6-pack’s printed support strip |
| Z interposer (rev F) | 22.6 × 29.6 mm | Held by the Z driver socket |
| Fake cutter (rev A), bench only | 69.5 × 62 mm | Four M3 holes; loose on the bench |

In the Fusion model the THC board sits 8 mm from the enclosure’s top wall. One of the 6-pack’s corner screws is under it, so the 6-pack is mounted first.

Measured from the 6-pack V1.8 board files:

- The 6-pack is 134 × 132 mm. Motor sockets sit 20.32 mm apart with 7.62 mm between neighbouring rows.
- Module socket 4 is the right-hand socket on the module edge, 66 mm from the motor socket row. Any motor socket reaches it with a 100 to 150 mm cable, so Z can stay on its planned socket.
- A standard module is 32 × 42 mm with one 3.5 mm mounting hole 31 mm from the header edge. The THC board is larger, 44.5 × 72.5 mm, and extends past the top and right edges of the 6-pack. Module socket 5 stays free.
- The Z driver cannot sit directly over the socket it plugs into, so the interposer shifts it 2.54 mm sideways. That leaves 2.5 mm to the next driver.

The dev board takes 5 V from the 6-pack through a diode, so a USB cable on it cannot feed the 6-pack or the Cat5 supply. Its 3.3 V output powers the RS-485 receiver and the arc OK pull-up. The Cat5 supply and the arc OK loop run from the 6-pack only.

- [ ] Confirm the on-hand dev boards are the 38-pin WROOM type (a WROVER board uses GPIO 16 and 17 internally)
- [ ] X and Y step taps: two jumper wires to the interposer’s 3-pin header, or a wider interposer that also carries the X and Y drivers
- [ ] Cutter ports: identify the 2-pin and 4-pin connector types and which pins carry arc OK
- [ ] Cutter: check that the foot face is flat and clear where the cutter board’s box is taped
- [ ] 6-pack: read the board version and confirm the Vcc jumper is at 3.3 V
- [ ] Enclosure: add a cable entry (keystone jack) for the Cat5 cable to the cutter board
- [ ] Interposer: trim the cable header’s solder tails flush. In the model one dips about 0.4 mm into the capacitor behind the Z socket
- [ ] Interposer: check that the J7 header added in rev F clears its neighbours on the 6-pack. It is not in the 3D model, and it can be left off: only the bench test uses it
- [x] Pico firmware: written in Rust, tested on an emulated chip, not yet on a real one
- [x] ESP32 firmware: written in Rust, tested on a simulated machine and an emulated chip, not yet on a real one
- [ ] ESP32 firmware: Wi-Fi setup page. Until then, settings go over USB
- [ ] Check that the on-hand ESP32 dev boards have chip revision 3.0 or newer (`espflash board-info`); the firmware does not start on older ones
- [ ] On the first cutter board: check the optocoupler serial link’s edges with a scope at 9600 baud. On the first cuts: calibrate the voltage scale against a meter on the arc voltage port

## Phase 2: X extension and tube rotator

Both add-ons use the X axis as built and wait until flat cutting is proven.

**X extension**

- A second length of extrusion joins end to end with splice plates in the T-slots.
- A further rail section butts against the first, aligned with a straightedge jig.
- The omega belt is swapped for a longer one. If extension becomes routine, X moves to bolt-on Mod 1 to 1.5 steel rack segments.

**Tube rotator (X + A)**

- The tube lies parallel to the X beam under the arm, on two shafts of urethane rollers.
- One shaft is driven by a NEMA 17 through a 4:1 to 5:1 belt reduction; a pinch roller prevents slip.
- The torch moves only in X while the tube rotates, with Y parked over the tube centerline.
- Roller surface speed equals tube surface speed, so the axis is calibrated in linear inches whatever the tube diameter.
- The work lead clamps to the tube end, or a brush rides on a collar. Cutting current never passes through the roller bearings.
- Cope profiles come from a Fusion unwrap or SheetCAM’s rotary plugin.
- Square tube needs a chuck on the tube centerline instead of rollers, and is out of scope for now.

## CAD model status

A parameter-driven model is in Fusion as “Fold-away plasma cutter” in the Plasma Table project, saved after every major change. All three axes, their drives, the slat table top, the beam-to-table mount and the folding cart are modeled. The “Table fold” joint moves from 0 to 90°. The table is fixed in the model, so the cart is the part that turns.

- **Parameters:** named user parameters drive every size and position. New with the rigid arm: `front_rail_y` (front rail on the beam’s lower slot), `arm_y0`, `arm_z0`, `mgn_slot_y` and `mgn_z0`. The hinge parameters from the folding version are still there but unused.
- **Structure:** Skeleton, Reference (cart tube, work area), X beam assembly, X carriage assembly (carriage plate, knee brace, side gusset, blocks, X motor and their hardware), Y arm assembly, Torch head assembly, and a hidden Vendor source geometry component holding the imported McMaster and HIWIN STEP files. A Z axis assembly holds the Z carriage and floating head, and the JEGS slat table is a linked document.
- **Orientation:** Y is up, X runs along the beam, and the arm extends along +Z.
- **Extrusions:** the X beam and Y arm use McMaster’s exact cross-sections, 6575N384 (80 × 80 mm quad, hollow) and 6575N393 (80 × 40 mm six-slot, hollow), extruded by `beam_len` or `arm_len` and positioned by parameter-driven move features.
- **Linear guides:** HIWIN’s own CAD for the HGH20CA and MGN15H blocks. The HGR20R rails have their counterbored M5 holes, 17 per rail at 60 mm pitch; the MGNR15R rail has 20 counterbored M3 holes at 40 mm pitch, 20 mm from each end.
- **Hardware:** every purchased part’s component name ends in its McMaster number or HIWIN model. Each fastener is one component with an instance at every hole, so a BOM counts them directly.
- **Motors:** both NEMA 23s are copied from the “NEMA 23” model in the Fusion Plasma Table project, including its Deutsch DT04-4P connector mount. That model has a 70 mm body and a 1/4 in (6.35 mm) shaft.
- **Joints:** X, Y, Z and the torch float each have a slider joint with real travel limits, so the axes can be dragged to their stops. Belts and pulleys stay still.
- **Not modeled yet:** the cables themselves (the chains are shown at one position and do not flex), and storage for the lead mast.

Findings from the model:

- **Front rail on a T-slot:** the front HGR20 rail had been centred between the beam’s front-face slots, which would have meant drilling and tapping. It now sits on the lower slot, which also spreads the two rails further apart.
- **MGN15 rail on a T-slot:** it had the same problem on the arm and now sits on the upper side slot, 60 mm above the arm’s bottom.
- **Arm position:** to fit 610 mm of Y travel ahead of the X rails, the 32 in arm starts 25 mm behind the beam’s rear face, and the 800 mm MGN15 rail runs from 22 mm behind it to 778 mm in front of it.
- **Y carriage clearance:** the Y carriage plate’s bottom edge sits 20 mm above the carriage plate, so it passes over the arm root.
- **Travel:** X 778 mm (30.6 in), Y 609 mm (24.0 in) and Z 62 mm (2.4 in), measured in the model to where parts touch. The FluidNC settings use 590 mm (23.2 in) of the Y travel, to stay clear of the limit switch and the hard stop.
- **Top block overhang:** the 44 mm wide HGH20CA blocks on the top rail overhang the beam’s rear face by 2 mm, because the rail sits in the rear T-slot 20 mm from that face.
- **Right top block direction:** fit the right-hand HGH20CA block on the top rail with its grease fitting facing left, toward the other block. Facing right, the fitting hits the belt tensioner housing about 8 mm early and X can’t reach its limit switch.
- **X motor position:** the shaft sits 74 mm from the beam’s rear face (`x_motor_z`), clear of the top HGH20CA block, and the top leg is bored for its pilot boss.
- **Block screw access:** with the latch and stop gone, all 16 block screws take a straight 4 mm hex key.
- **Interference:** the only overlaps are by design: threads in nuts and tapped holes, the T-nuts’ spring tabs, and the weld tabs in their slots.
- **Table joints:** one of the four joints placing the table (Planar 5) conflicts with the other three and shows a warning. It appears redundant.

## Open questions and next steps

Decided:

- **X carriage:** one laser-cut and bent 3/16 in plate, so there is no carriage weld to distort.
- **Plasma cutter:** Hynade CUT60DN with its hand torch.
- **Torch trigger:** the cutter’s dry-contact CNC port, closed by the controller’s relay module.
- **Controller:** FluidNC on the on-hand 6-pack board.
- **Torch height:** probe before each pierce. The height control then holds the torch height from the arc voltage; with it switched off, the cut runs at a fixed height. The cutter’s arc-OK signal reaches FluidNC through the THC board.
- **Height control:** a separate plug-in board between the 6-pack and the Z driver, fed by the cutter’s arc voltage output. FluidNC stays unmodified.
- **Rigid arm:** the machine bolts to the slat table and folds with it, replacing the folding arm.
- **Table:** open slats, no water table; it folds 90° on the cart, near its balance point, with the beam on top.
- **Arm orientation:** 80 mm side vertical.
- **Torch:** handle along X, cable end pointing away from the Y carriage.
- **Y drive:** belt, with a bumper at the far end as the hard stop and stowed rest.
- **Outrigger:** not for now.
- **Storage:** the folded machine goes under the router cart lengthwise and may stick out about 6.4 in. The opening is about 42 in tall × 36 in wide × 36 in deep, which leaves about 2.6 in of height to spare.

Deferred until measured or back in scope:

- [ ] Measure the HGR20 rail hole pitch and end offset, and the HGH20CA block hole pattern
- [ ] Identify the NEMA 23 motors and their rated current; confirm the four on-hand drivers can supply it
- [ ] Measure the round section of the hand torch (34.93 mm assumed, but the shield cup’s listed 28 mm suggests about 30 mm), the height of that section, and the distance from the end of the handle to the nozzle tip (35 mm assumed)
- [ ] CUT60DN arc voltage: the listing shows a 1:1 output (2-pin port, pin 1 positive), so it carries the full arc voltage, over 100 V. It needs a divider and isolation before it reaches the controller. The listing also confirms blowback, non-HF start. Verify both with the manual
- [ ] Plasma cutter: measure it. The model uses about 13.5 in long × 7 in wide × 12.3 in tall with the handle up, worked out from the listing photos, probably within 1/2 in or so. Amazon’s 13.58 × 13.78 × 16.93 in is most likely the shipping carton. Do this before cutting the tray. It has 7.2 in of width under the beam overhang, so check the case is no wider than 7 in, and that Hynade allows running it standing on its back end. Also measure the rigid length of the torch connector (8 in assumed), and the enclosure’s flange holes before printing its feet

Next steps:

1. Measure the on-hand rails, blocks and motors.
2. Build a pen-plotter version: plot a 20 in square with diagonals and 1 in circles; diagonals should match within 0.010 in.
3. Run the 3 lbf stiffness test at the torch, and check squareness after folding and redeploying the table.
4. Fit the Z axis and torch; cut 16 ga test parts and measure bolt-hole positions.
5. Add the X extension and tube rotator.

## Sources

Reference designs and data behind this doc, gathered in the research report for this project:

- [Langmuir CrossFire features](https://www.langmuirsystems.com/crossfire/features): cantilevered gantry precedent
- [Paragweld portable cantilever cutter](https://www.paragweld.com/centiliver-portable-type-cnc-flame-plasma-cutting-system): single rail with a one-sided arm
- [JD’s Garage CNC plasma plans](https://jdsgarage.bigcartel.com/product/cnc-plasma-cutter-plans): printed-part cantilever build
- [Hypertherm Powermax45 cut charts](https://images.machineryhouse.com.au/products/ZP8990/PDF/GDE_810050_R0_Duramax_Cut_Charts_Powermax45_1721179156.pdf): cut speeds and heights
- [Quick-folding 4x8 plasma table thread](https://en.cncarena.com/forum/thread/288786-unique-quick-folding-4x8-cnc-plasma-table/): over-center latch and lead boom
- [Langmuir forum: rotary axis for tube notching](https://forum.langmuirsystems.com/t/adding-a-rotary-axis-for-tube-notching/24253): roller-driven rotators
