# Hair values

Hair is three layers. Use as few as the style needs.

1. **Surface**: a combed cap over the skull. Its strands are painted along the comb, so it already looks like hair.
2. **Locks**: flat, tapered strips that lie on the surface and break the outline.
3. **Sheet**: one thick curtain for hair past the ears, with a few hanging locks.

## Colour
`colour` base, `light` highlights (found from the base if left out), `grey` colour for the temples, `seed` another random layout.

## Comb
| Value | Default | What it does |
|---|---|---|
| `flow` | `"down"` | `"down"` from the crown, `"back"` swept back, `"up"` raised front then back, `"part"` to both sides of a parting |
| `part` | 0.16 | Where the parting is; above 0 is the character's left |
| `droop` | 0.6 | How soon the sides turn down |
| `wave`, `curl`, `wild` | 0, 0, 0.12 | Waves, curls, disorder between locks |

## Surface
`volume` height on top, `side`, `nape`, `rise` extra height at the front, `ridge` depth of the combed grooves, `crop` 1 for clipped hair with no strands (use with `locks=0`), `fade` how slowly it thickens from the edge (0.13 full, 0.4 short barber's fade).

## Locks
| Value | Default | What it does |
|---|---|---|
| `locks`, `steps` | 46, 7 | How many, and sections in each. Triangles are about `locks × steps × 6` |
| `length`, `side_length` | 0.34, same | `side_length=0` leaves the sides and back smooth: right for most short hair |
| `low` | 0.45 | Where the top ends and the sides start. Higher keeps locks to the crown |
| `width`, `thick`, `tip` | 0.15, 0.022, 0.06 | Keep them flat. A thick lock looks like a sausage |
| `flick` | 0 | Lifts the tips |
| `fringe` | 0 | Extra length at the forehead |

Make locks at least three times as long as they are wide and dense enough to overlap.

## Long hair
`long` is the height where the sheet ends: 4.08 rests on the shoulders, 3.7 is past them, 3.2 is mid-back. Over the shoulders it stops on top of them, so arms do not cut through it. `front_hang` from 0 to 1 brings the sheet forward beside the face. `hang`, `hang_length`, `hang_width` add loose locks. Set `ears=False` in the face.

`extra` takes your own locks: `[{"path": [[x, y, z], ...], "w": 0.1}]`, for a braid, a loose strand or one curl on the forehead.

## Recipes
| Style | Start from |
|---|---|
| Short curls, raised at the front | `examples/Saltlight/face.json` |
| Clipped hair with a full beard | `harbour-cook` in `examples/faces.json` |
| Long and parted, past the shoulders | `kite-runner` in `examples/faces.json` |
| Bald | `ridge-troll` in `examples/faces.json`: leave out `hair` and set `scalp` to the skin colour |
