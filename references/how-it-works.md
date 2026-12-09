# How the generator works

A build script makes **parts** (closed shapes), joins them into **pieces** (finished meshes, each on a joint), then exports. Everything is `from tailor import *`. The docstrings in `scripts/` have the details; search there for a name before you guess its arguments.

## Space
1 unit is 1 stud. The model faces -Y, its left is +X, up is +Z, the ground is z 0. Roblox (X, Y, Z) is (-x, z, y) of Blender.

## Order of a script
1. `start({"Name": "#RRGGBB"})`: the palette. Parts refer to colours by name.
2. `rig({"Joint": (x, y, z)})`: the points that parts turn on. Leave it out for an R6 character.
3. Make parts. `piece(name, [parts], joint, kind)` joins them into one mesh.
4. `done(__file__, pose, scale=1.0, glow="#FFFFFF")`: colours, files, `spec.json`. `pose` is `{"Joint": (x, y, z)}` in degrees, used for the statue and the sheet only. A negative x swings a limb forward.

## The R6 body
| Part | Centre | Size | Joint |
|---|---|---|---|
| Torso | (0, 0, 3) | 2 × 1 × 2 | (0, 0, 3) |
| Arms | (±1.5, 0, 3) | 1 × 1 × 2 | (±1, 0, 3.5) |
| Legs | (±0.5, 0, 1) | 1 × 1 × 2 | (±0.5, 0, 2) |
| Head | z 4.0 to 5.2 | 1.2 high | (0, 0, 4) |

The blocks keep these sizes, so ordinary R6 animations fit. Shape comes from what is sewn on them.

## Sewn surfaces: `Garment`
This is the main idea. Clothes, bodywork and walls are **one sewn surface**, not plates stuck on a box.

A garment is a flat pattern in (u, z), as a tailor would cut it. u runs round the form in studs from the middle of the front, positive to the model's left; z is the height. You draw into the pattern, and the kit triangulates it so that every colour edge is a real mesh edge. Then it wraps the pattern round the form, lifts each point by the height of the items under it, darkens edges and hollows in the vertex colours, and sews the seam shut. So no texture is needed and colour edges stay sharp at any distance.

```python
g = Garment(Block((0, 0, 1), (2, 1, 2), 0.1), "Cloth", grid=0.2)
g.panel(rect(-0.4, 0.4, 0.6, 1.4, 0.05), "Leather", 0.04, stitch=0.04)  # raised piece with a sewn edge
g.band(0.2, 0.35, "Leather", 0.05)          # all the way round
g.seam([(0, 0.4), (0, 1.8)])                # narrow valley
g.fold([(-0.5, 1.6), (0, 1.5), (0.5, 1.6)]) # crease in cloth
part = g.make()                             # make(mirror=True) for the other side
```

- Items are drawn in order. A later panel covers an earlier one.
- `both=True` repeats an item at -u. `h` below 0 sinks a panel, for glass or grooves.
- `cut(outline)` keeps only the inside; `cut(outline, hole=True)` makes a hole with a thick rim.
- `scales(outline, mat)` fills an area with overlapping scales.
- `puff` gives padding; `soft` is the width of the rounded edge.
- On the torso: front 0, left side 1.5, back 3. On limbs: front 0, outside 1, back 2, inside 3. On any other block: half the width plus half the depth is the middle of the side, and twice that is the back.

**Forms** to cut on: `Block` (rounded box), `Pod` (round-cornered body for packs), `HeadForm` (the head), `Top` (dome on a block), or your own class with `at(u, z, lift)`, `lo`, `hi`, `round` and `corners()`.

**Ready-made clothes** in `tailor.py`: `torso`, `arm`, `leg`, `shoulder`, `fist`, `dress` (all five body parts at once), `belted`, `boots`, `gloves`, `strap`, `kneepad`, `holster`, `zipper`, `ribs`, `line`, `stand`. In `r6wear.py`: `cape`, `skirt`, `collar`, `yoke`.

## Hats, masks and helmets: `HeadForm`
`HeadForm(face_values, gap)` is the sculpted head as a form, so a helmet fits the face under it. u is in studs at radius 0.6, 0 at the nose, about 3.77 round. z is the true height up to 4.88 (`rim`), then runs over the crown.

```python
form = HeadForm({}, 0.05)
g = Garment(form, "Steel", -form.round / 2, grid=0.12, caps=False)
```
Give it the character's own values with `values(__file__)`. Raise `gap` to go over hair.

## Other shapes
| Tool | For |
|---|---|
| `lathe(centre, [(distance, radius)], mat, n, axis, up)` | Anything round: wheels, lamps, buttons, barrels. Upright: axis `(0, 0, 1)`, up `(0, -1, 0)` |
| `rope(points, sizes, mat)` | Tubes along a curve: limbs, horns, tails, handles, leaves, cables |
| `box(centre, size, bevel, mat, rot, taper)` | Planks, crates, beams |
| `ball(centre, radii, mat)` | Lumps and eggs |
| `prism(outline, thick, mat, frame, bevel)` | Flat shapes: blades, signs, gables, gears |
| `melt(parts, mat, voxel, smooth, faces)` | Several parts into one soft skin, as if sculpted. Creatures start here |
| `lay(outline, target, mat)` | A flat shape laid on a curved one: eyes, badges, spots |
| `on(target, x, z)`, `on_ray(target, start, way)` | A point on a surface, to plant things on it |
| `slab`, `cloth`, `sheet` | Thick sheets from a grid of points: flags, wings, sails |
| `place(part, at, turn, size)` | Moves a part that was built upright at the origin |
| `grip(side)` | Frame of an item in an R6 fist |

## Faces
One height field, `surface()` in `sculpt.py`, describes the head: jaw, brow, nose, lids, lips. The mesh takes its points from the field, and the painter in `features.py` and `brush.py` takes its shading from the same field, so painted shadows sit exactly on sculpted shapes. The result is a 1024 px skin texture. See `face-spec.md`.

`portrait(__file__, at=, turn=, size=)` puts the head on another body.

## Hair
Three layers: a combed cap with painted strands, flat locks that break the outline, and a thick sheet for long hair. See `hair-style.md`. The hair is made from the same face values, so it fits the skull.

## Finishing
`piece` joins its parts, reports parts that touch nothing (`LOOSE`), reduces the mesh to its limit, cleans it and sets sharp edges. `soft=["Fur"]` gives a colour no sharp edges; `crisp=` makes every fold sharp; `keep=` protects a colour's parts from reduction.

| Kind | Most triangles | Reduced automatically |
|---|---|---|
| `small` | 1,000 | yes |
| `medium` | 2,400 | yes |
| `weapon` | 3,200 | yes |
| `head` | 4,000 | yes |
| `large` | 8,000 | yes |
| `part` (body parts) | 3,200 | no: reduction ruins panels, so build it lean |
| `Torso`, `Head` of a character | 7,000, 4,000 | no |

`cap=` in `piece` sets another limit for the reduction. For a very large building, use several pieces.

## Large things
Edges, gaps and folds suit models 1 to 8 units big. Build a house 5 units high and export it with `scale=4`. `spec.json` has the final sizes and joints.
