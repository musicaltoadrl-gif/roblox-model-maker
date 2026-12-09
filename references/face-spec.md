# Face values

Lengths are in studs (the head is 1.2 high). Values near 1.0 are multipliers of an average adult. Any value left out keeps its default from `SPEC` in `scripts/sculpt.py`.

## Skull and skin
| Value | Default | Range | What it does |
|---|---|---|---|
| `skin` | `#E2AE8C` | any | Base colour. Redness and shadow are derived from it, so green or purple skin works |
| `age` | 0.25 | 0 to 1 | Lines on the forehead, beside the eyes and mouth |
| `jaw` | 1.0 | 0.85 to 1.25 | Width of the jaw |
| `square` | 0.5 | 0 to 1 | 0 is an oval jaw, 1 a hard corner |
| `chin`, `chin_w` | 1.0 | 0.7 to 1.5 | How far the chin stands out, and its width |
| `cheek`, `hollow` | 1.0, 0.4 | 0 to 1.5, 0 to 1 | Cheekbone, and the hollow under it. Gaunt: `hollow` 0.9 |
| `width`, `neck` | 0.97, 1.0 | 0.9 to 1.1 | Width of the whole head and the neck |
| `brow_ridge` | 0.6 | 0 to 1.3 | Bone over the eyes. Low for softer faces |
| `muscle` | 0 | 0 to 1 | Heavy, swollen brow and cheeks for giants |
| `seed` | 1 | whole number | Other random skin detail |

## Nose
`nose_l` length, `nose_w` width, `nose_out` how far it stands out, `nose_bridge` height of the bridge. All 1.0; keep within 0.75 to 1.5.

## Eyes
| Value | Default | What it does |
|---|---|---|
| `eye_x`, `eye_z` | 0.232, 4.615 | Place. Move by 0.02 at most |
| `eye_w` | 0.126 | Half width. 0.11 narrow, 0.135 large |
| `eye_up`, `eye_low` | 0.053, 0.034 | Opening above and below the middle. A squint is 0.042 and 0.028 |
| `eye_tilt` | 0.012 | Outer corner higher than the inner one |
| `hood` | 0.35 | How heavy the upper lid is |
| `gaze` | 0 | Sideways look |
| `iris`, `iris2`, `iris_r` | | Colour, colour of the character's right eye if it differs, size |
| `glow_eyes` | none | A colour: the whole eye is lit |
| `liner`, `lashes`, `shadow` | 0, 0.4, none | Make-up: line, lash strength, colour of the lid |

## Brows
`brow` colour, `brow_t` thickness (0.03 thin, 0.06 heavy), `brow_tilt` drop to the nose (0.008 calm, 0.045 furious), `brow_arch`, `brow_gap` distance from the middle, `brow_len`, `brow_up` height over the eye, `brow_raise` lifts one brow.

## Mouth
`lips` colour, `paint_lips` 0 to 1 for lipstick, `lip_w` half width, `lip_up` and `lip_low` fullness, `smile` (0.02 smirk, -0.02 grim), `mouth_z` height, `blush`.

## Hair on the head and face
| Value | What it does |
|---|---|
| `beard` | `None`, `"stubble"`, `"short"`, `"full"`, `"goatee"`, `"moustache"` |
| `beard_c` | Its colour |
| `scalp` | Colour under the hair. Always set it to the hair colour, or thin places show skin |
| `hairline` | Height at the middle of the forehead, 4.99 |
| `temple`, `peak` | Receding temples (above 0), widow's peak (above 0) |
| `ears`, `ear_point` | `ears` is `False` when long hair or a helmet covers them. `ear_point` 0.2 gives pointed ears |

## Marks
`marks` is a list. Places are x (character's left is positive) and z.
```json
{"line": [[0.2, 4.85, 0.002], [0.22, 4.6, 0.006], [0.21, 4.4, 0.002]], "c": "#A8604E", "scar": true}
{"shape": [[-0.05, 4.8], [0.05, 4.8], [0, 4.7]], "c": "#D8B23A", "round": true, "k": 0.9, "soft": 0.003}
```
In a line, the third number is the half width. `k` is strength and `soft` is the blur of the edge.
