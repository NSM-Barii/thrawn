# 3D prints

The roof mount and enclosure for Thrawn's 3 cameras. Designed by NSM Barii.

> **Work in progress.** Parts may change as the design gets more road time.

## Will it fit my car?

**The roof mount was made for my car, a Cadillac.** It may not fit your sunroof as is, so measure before you print.

The camera box works on any car. If your sunroof is a different size, you just have to make your own roof connectors:

- **Keep:** the camera cradle, bottom box and camera covers.
- **Make your own:** the roof holders, roof cradle connectors and bottom connectors, sized for your sunroof.
- **Match these holes:** the box bolts down with 4 M3 screws in a **34 x 66mm** rectangle, measured center to center.

Got it working on another car? Send a pull request with your STLs and the car it fits.

## Parts

16 pieces total. Sizes are in mm.

<div align="center">
  <img src="../pics/parts.png" alt="All 9 printed parts with their file names and how many to print" width="90%"/>
  <p><em>Every part and how many to print. Not shown to the same scale</em></p>
</div>

| File | Print | Size |
|---|---|---|
| [`tri_camera_cradle.stl`](tri_camera_cradle.stl) | 1 | 210 x 150 x 48 |
| [`tri_camera_bottom.stl`](tri_camera_bottom.stl) | 1 | 210 x 150 x 53 |
| [`ir_camera_cover_x3.stl`](ir_camera_cover_x3.stl) | **3** | 55 x 57 x 45 |
| [`bottom_connector_x2.stl`](bottom_connector_x2.stl) | **2** | 54 x 100 x 5 |
| [`roof_cradle_holder_far_left.stl`](roof_cradle_holder_far_left.stl) | 1 | 60 x 166 x 79 |
| [`roof_cradle_holder_left.stl`](roof_cradle_holder_left.stl) | 1 | 60 x 210 x 5 |
| [`roof_cradle_holder_right.stl`](roof_cradle_holder_right.stl) | 1 | 60 x 210 x 5 |
| [`roof_cradle_holder_far_right.stl`](roof_cradle_holder_far_right.stl) | 1 | 60 x 166 x 79 |
| [`roof_cradle_connectors_x5.stl`](roof_cradle_connectors_x5.stl) | **5** | 60 x 76 x 3 |

`_x2`, `_x3` and `_x5` in a file name means print that many.

## Print settings

What I used:

| Setting | Value |
|---|---|
| Material | [ASA](https://www.amazon.com/dp/B0FB9CX7GZ) |
| Nozzle | 260°C |
| Bed | 100°C |
| Wall loops | 6 |
| Infill | 25% |
| Supports | None |

ASA handles sun and heat well, which matters on a car roof. It gives off fumes and can warp, so use an enclosed printer and good ventilation.

## Hardware

Screws go into **heat-set inserts**:

- [M3 inserts](https://www.amazon.com/dp/B0FKBJ8LH6), 5mm long, 4mm wide
- [M2 inserts](https://www.amazon.com/dp/B0D3VD2TBN), 4mm long, 3.2mm wide
- [M2 screw kit](https://www.amazon.com/dp/B0GKMVNG4D)
- [M3 screw kit](https://www.amazon.com/dp/B0FQJQNHF5)

| Joint | Screws | Hole depth | Suggested screw |
|---|---|---|---|
| Cameras to cradle | 12x M2 (4 per camera) | 4mm | M2x4 |
| Camera covers to cradle | 9x M3 (3 per cover) | 7mm | M3x8 |
| Cradle to bottom box | 10x M3 | 7mm | M3x8 |
| The 2 outer roof joints | 8x M3 (4 per joint) | 11mm all the way through | M3x12 |
| Middle roof joint, up into the box | 4x M3 | 8mm through, then 7mm into the box | M3x12 |
| Bottom connectors to the far left / right legs | 6x M3 (3 per leg) | 4mm | M3x8 |

**Bottom of the box:** there are 16 M3 holes (7mm deep), but you **don't need inserts in all of them** (Future proofing for future projects). I only used 4: the ones in the middle, close to the USB hole. They line up with the middle roof cradle connector.

Screw lengths are worked out from the hole depths, so test one before you buy a big pack. The leg holes are only 4mm deep, so a 5mm insert sticks out about 1mm there.

## How it goes together

It mounts through an **open sunroof**. The plates rest on top of the roof, and the two legs go down through the opening.

<div align="center">
  <img src="../pics/me_with_mount.jpg" alt="The assembled roof holders in one hand and the camera box in the other" width="75%"/>
  <p><em>The roof holders (left) and the camera box (right)</em></p>
</div>

<div align="center">
  <img src="../pics/assembly.png" alt="The roof mount and camera box pulled apart to show how the parts line up" width="95%"/>
  <p><em>Everything pulled apart. The 3 camera covers are left out so you can see inside</em></p>
</div>

1. Press in the heat-set inserts. On the bottom of the box, only the 4 middle holes near the USB hole need them.
2. Screw the 3 cameras into the cradle and run their cables through the slots.
3. Screw a cover onto each camera holder.
4. Mount the [USB coupler](https://www.amazon.com/dp/B0FHCTSZSM) in the round hole on the bottom of the box. Inside, plug in the USB splitter and connect the 3 cameras to it. The extension cable plugs in from the outside.
5. Put the cradle on the box with the **cameras facing up**, then screw it down. The screw heads sit inside the recesses.
6. Line up the roof holders: **far left, left, right, far right** (about 750mm long). The 5 roof cradle connectors go like this:
   - **The 2 outer joints:** one connector on top and one on the bottom.
   - **The middle joint:** one connector on the bottom only. The box sits on top, and the 4 screws go up through the connector and the holders into the box.
7. Open the sunroof and lower the two legs through it, so the plates rest on the roof. Run the USB cable through too.
8. From inside the car, screw a bottom connector onto each leg so it holds under the roof.

## Before you print

- The biggest parts are **210mm** long, so check that they fit your printer's bed.
- Built for the [Arducam OV2710 camera](https://www.amazon.com/dp/B0829HZ3Q7) (38 x 38mm board).
- **Measure your sunroof.** The legs are about 675mm apart, outside to outside, and reach about 74mm below the plates.
- The sunroof stays open while it's mounted, so don't leave it on in the rain.
- This goes on the roof of a moving car. Make sure everything is tight before you drive.
