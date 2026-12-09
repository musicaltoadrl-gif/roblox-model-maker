---
name: roblox-model-maker
description: Make original, detailed 3D models for Roblox with Python scripts in headless Blender, with no image generator and no paid service. Works for any subject - R6 characters and heroes, creatures, pets, weapons, props, hats and helmets, vehicles, buildings, faces and hair. Gives a .glb for Roblox Studio, a .blend, a spec of joints and triangles, and a review picture. Use this whenever someone wants a 3D model, mesh, character, outfit, skin, pet, monster, tool, accessory, car, house or scenery piece for a Roblox or blocky game, or wants one fixed ("the face looks flat", "add a cape", "too many triangles"), and when they ask what this skill does or how to use it.
---

# Roblox model maker

You write a short `build.py` that describes the model. The kit in `scripts/` turns it into clean meshes, checks them, exports them and renders a review sheet. You look at the sheet and fix what is wrong.

`SKILL_DIR` below means the folder that holds this file. Use its full path in commands.

## First: tell the user how it works

**Started with no task** (or asked "how does this work?"): explain the points below in plain words, then ask what they want to make. Do not build anything yet.

> **What it does.** I make 3D models for Roblox by writing a build script and running it in Blender. It can be a character, creature, pet, weapon, prop, hat, vehicle or building. Characters can have a sculpted face and combed hair.
>
> **What you need.** Blender, free from blender.org. You do not have to open it. Usual places:
> - macOS: `/Applications/Blender.app`
> - Windows: `C:\Program Files\Blender Foundation\Blender <version>\blender.exe` (run the scripts in Git Bash)
> - Linux: `blender` on the PATH, or `/snap/bin/blender`
>
> If it is somewhere else, set `BLENDER` to the full path of the program.
>
> **How to ask.** Say what it is, how it should look (two or three colours, the main shapes, the mood), how big it is in studs, and which parts must move. Pictures of your own design help. I choose anything you leave out.
>
> **What you get.** A folder with `<Name>.glb` to import into Roblox Studio, `<Name>_statue.glb` in a pose, `<Name>.blend` to edit by hand, `spec.json` with joints and triangle counts, the textures of a face or hair, and `review/<Name>.png` with views from all sides.
>
> **Example.** "Make a pet: a round hedgehog with fern leaves instead of spines, 3 studs long, legs and head on their own joints."

**Started with a task**: say in two or three sentences what you will make, where the files will go and that you will show a review sheet. Then start. Ask a question only if the answer changes the model and you cannot choose sensibly.

## Steps

### 1. Study the subject
Write one line for each before any code: outline from far away, the two or three features that identify it, palette (4 to 8 colours, one main), materials, size in studs, parts that move. For a real kind of thing (a tractor, a heron), look at a few pictures from different sides. View them only: do not trace or copy them into the model.

Make original designs, or designs the user has the rights to. If a request names a character or brand that belongs to someone else, offer an original design with the same role and mood.

### 2. Choose the body
| Subject | Body | Start from |
|---|---|---|
| R6 character | Built-in blocks: `torso`, `arm`, `leg`, `dress` | `examples/Saltlight` |
| Hat, helmet, mask | `rig({"Head": (0, 0, 4)})` and `HeadForm` | `examples/DiveHelm` |
| Creature, pet | `rig({...})`, body from `melt` | `examples/Fernhog` |
| Vehicle, machine | `rig({...})`, `Garment` on a `Block`, wheels from `lathe` | `examples/LampCart` |
| Building, scenery | `rig({...})`, `Garment` on a `Block`, `scale=` | `examples/NetLoft` |
| Weapon, tool, prop | `rig({"Handle": (0, 0, 0)})`, `lathe`, `rope`, `prism`, `box` | the staff in `examples/Saltlight` |

Read the nearest example's `build.py` first: it is the quickest way to learn the kit. Then read `references/how-it-works.md` for the tools you need.

### 3. Write the build script
Make a folder in the user's project, named after the model, with `build.py` in it. It may be anywhere; the model takes the folder's name.

```python
"""Lantern, a hand lamp. Prop."""
from tailor import *  # noqa: F403

start({"Brass": "#B8863B", "Glow": "#FFD070"})
rig({"Handle": (0, 0, 0.9)})
up = (0, 0, 1), (0, -1, 0)
piece("Lantern", [
    lathe((0, 0, 0), [(0, 0.3), (0.08, 0.32), (0.14, 0.24)], "Brass", 20, *up),
    lathe((0, 0, 0.6), [(0, 0.26), (0.06, 0.28), (0.2, 0.08)], "Brass", 20, *up),
    rope([(-0.2, 0, 0.64), (-0.18, 0, 0.95), (0.18, 0, 0.95), (0.2, 0, 0.64)], (0.03, 0.03), "Brass", 8),
] + [rope([(x, y, 0.05), (x, y, 0.65)], (0.02, 0.02), "Brass", 6, 1) for x in (-0.16, 0.16) for y in (-0.16, 0.16)], "Handle", "medium")
piece("GlowLantern", [lathe((0, 0, 0.1), [(0, 0.2), (0.25, 0.23), (0.52, 0.2)], "Glow", 16, *up)], "Handle", "small")
done(__file__, glow="#FFD070")
```

Build big shapes first and look at them before you add detail.

### 4. Faces and hair (only if it has a human-like head)
Save `face.json` beside `build.py` as `{"face": {...}, "hair": {...}}` and call `portrait(__file__)`. Start from the nearest entry in `examples/faces.json` or from `examples/Saltlight/face.json`. The values are in `references/face-spec.md` and `references/hair-style.md`.

Change only what this person needs, and push the two or three traits that identify them about 30% further than feels natural: a head is small on a phone. To look at faces alone, at about ten seconds each:
```sh
sh SKILL_DIR/scripts/blender.sh -P SKILL_DIR/scripts/preview.py -- path/to/face.json faces.png
```

### 5. Build and read the checks
```sh
sh SKILL_DIR/scripts/build.sh path/to/Model
```
It takes 5 to 60 seconds. Several folders can follow each other. The full log is in `review/run.log`.

| Line | Meaning | Do |
|---|---|---|
| `OVER` | Mesh has more triangles than its kind allows | Fewer panels, a larger `grid`, lower `n`; or split it into two pieces |
| `LOOSE` | A part touches nothing in its piece: name, number, colour, a point on it | Move it or make it longer so that it goes into its neighbour |
| `OPEN` | A hole in a garment near these points | Two lines almost meet: move one by 0.02 or more |
| `TRIS total` | Triangles and size (x, y, z) in studs | Compare with the size the user asked for |

An error stops the build and shows the last lines of the log.

### 6. Look at the sheet
Open `review/<Name>.png`. Always look; the checks cannot see an ugly model. Go through these in order, because early faults hide later ones:

1. **Outline**: can you tell what it is from the small views?
2. **Proportion**: is anything too thin to see on a phone? Under 0.03 studs disappears.
3. **Contact**: does anything float, cut through its neighbour or sink in?
4. **Colour**: one main colour, one second colour, small accents. No big area without a seam, edge or shade.
5. **Back, top and underside**: finished too?
6. **Face**: eyes level, upper lids over the iris, hair with no bald patch.

Fix the biggest fault, build again. After two failed tries at one fault, read the function that makes it instead of changing the number again. Then show the user the sheet.

### 7. Into Roblox Studio
1. In Studio, use **Import 3D** and choose `<Name>.glb`. Keep the meshes separate. Check the size against `spec.json`.
2. The `.glb` is in studs. If the importer asks for a unit, choose the one that gives the size in `spec.json`.
3. Each mesh has its origin on its joint. `meshes.<mesh>.weld_to` in `spec.json` names the joint that carries it. Weld still parts with `WeldConstraint`; use `Motor6D` or `HingeConstraint` for parts that move.
4. For an R6 character, weld each mesh to the body part with the same name as `weld_to`, and hide the plain body part.
5. Set meshes whose name starts with `Glow` to the Neon material, with the colour `glow` from `spec.json`.
6. Keep the mesh colour white: the colours are in the vertices, and Roblox multiplies the two.

Importing uploads the meshes to the user's Roblox account. Ask before you do it for them.

## Faults seen before

| Looks like | Cause | Change |
|---|---|---|
| Plates stuck on a box | Every detail is its own `box` | Cut the details into one `Garment` with `panel`, `band` and `seam` |
| Flat, plastic surface | No edges or folds | `seam`, `fold`, `stitch=` on panels, `puff=` for padding |
| Big thing looks smooth and empty | Built at full size | Build it 3 to 8 units high and use `scale=` in `done` |
| Panel colour missing | A later panel covers it | Items are drawn in order: move it later |
| Creature looks like separate balls | Parts only overlap | `melt` them into one skin |
| Leaves or seeds stuck on the hair | Short locks with gaps | Longer `length`, more `locks`, or `side_length` 0 |
| Doll stare | Whole iris visible | Raise `hood`, lower `eye_up` |
| Angry when they should be calm | `brow_tilt` and `hood` both high | Lower `brow_tilt` first |
| Spike between the brows | `muscle` and `brow_ridge` both high | Keep their sum under about 2.3 |
| Everyone looks related | Only colours were changed | Change `jaw`, `square`, `nose_w`, `nose_l`, `brow_ridge`, `eye_tilt` |

## Limits
Say these when they matter to the request.

- Parts are rigid and turn on joints. There are no bones, skin weights or animations, so no R15 bodies that bend and no layered clothing.
- Style: clean, rounded, slightly stylised. Not photoreal. Colours are in the vertices; only faces and hair have a painted texture.
- A full character has about 13,000 to 25,000 triangles. That suits a hero, not a crowd of fifty.
- Tested on macOS only. The Windows and Linux paths, the import into Studio and speed on phones have not been tested.
