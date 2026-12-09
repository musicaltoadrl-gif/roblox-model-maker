# Roblox model maker

A skill for Claude Code that makes original 3D models for Roblox. You describe the model; Claude writes a build script, runs it in Blender without a window, checks the mesh and looks at the result. It uses no image generator and no paid model service.

It works for characters, creatures, pets, weapons, props, hats, vehicles and buildings.

![Five original example models: a lighthouse keeper, a diving helmet, a fern hedgehog, a delivery cart and a stilt hut](docs/examples.png)

## Install

You need [Blender](https://www.blender.org/download/) and Claude Code.

```bash
git clone https://github.com/musicaltoadrl-gif/roblox-model-maker.git ~/.claude/skills/roblox-model-maker
```

Or copy this folder to `~/.claude/skills/roblox-model-maker`. Start a new Claude Code session afterwards.

Blender is found on the PATH, in `/Applications` on macOS, in `/snap/bin` on Linux, and in `C:\Program Files\Blender Foundation` on Windows with Git Bash. If yours is somewhere else, set `BLENDER` to the full path of the program.

## Use

Type `/roblox-model-maker` on its own for an explanation, or ask for a model:

> /roblox-model-maker Make a pet: a round hedgehog with fern leaves instead of spines, 3 studs long, legs and head on their own joints.

You get a folder with:

| File | For |
|---|---|
| `<Name>.glb` | Import into Roblox Studio. Each mesh has its origin on its joint |
| `<Name>_statue.glb` | The same model in a pose |
| `<Name>.blend` | Editing by hand |
| `spec.json` | Size, joints, triangles, what to weld to what |
| `textures/` | Skin and hair textures, if it has a face |
| `review/<Name>.png` | Views from all sides |

## Build the examples yourself

```bash
sh scripts/build.sh examples/Saltlight
```

The review sheet looks like this:

![Review sheet of Saltlight: four full views, close views of the head and chest, and single pieces](docs/saltlight-sheet.png)

| Example | Kind | Triangles |
|---|---|---|
| `Saltlight` | R6 character with face, hair and staff | 19,121 |
| `DiveHelm` | Helmet | 2,322 |
| `Fernhog` | Creature with its own joints | 7,816 |
| `LampCart` | Vehicle with turning wheels | 5,190 |
| `NetLoft` | Building with a hinged door | 6,178 |

## How it works

Surfaces are cut as flat patterns and sewn round a form, so every colour edge is a mesh edge. Faces come from one height field that gives both the shape and the painted shading. See [references/how-it-works.md](references/how-it-works.md).

## Limits

- Parts are rigid and turn on joints. No skinned meshes, R15 bending bodies or animations.
- Tested on macOS only. The Windows and Linux paths, the import into Roblox Studio and speed on phones have not been tested.
