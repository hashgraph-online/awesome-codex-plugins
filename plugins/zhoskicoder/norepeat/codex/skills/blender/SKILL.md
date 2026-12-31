---
name: blender
description: Build, change, render or look inside Blender files (.blend, .glb) with a few lines of text instead of Python. Use for any Blender work.
---

The `blendpeek` program comes with this plugin. It is not on the path: run it from the shell by its full path, `bin/blendpeek` (`bin\blendpeek.exe` on Windows) in the plugin's folder, which is three levels above this file.

Below it is written as `blendpeek`. It starts Blender itself, in the background. Write TEXT in the command, in single quotes; Windows PowerShell needs \" for each double quote in it. If it is over 5,000 characters, save it and give the file instead:

    blendpeek build 'TEXT' -o room.blend       makes a file; .glb too; -f replaces an old one
    blendpeek edit room.blend 'TEXT'           changes a file in place
    blendpeek room.blend                       what is in a file: names, sizes, places, modifiers, materials (of some: room.blend 'Chair_*')

`build` and `edit` check the text and print what they made or changed, with its measurements, so there is no need to look before or after. If something is wrong, such as a name, nothing is written and the message lists what there is. `--render view.png --render-size 640x360` after either one shows how it looks, and `--near Mug` only that thing, from near; correct a picture with `edit`. `blendpeek render room.blend view.png 1920x1080` renders a file as it is.

For a picture that should look like a photo, read `blendpeek syntax photo` first: how to light and frame it, with an example. Print all of it, 10,000 characters, because the parts belong together.

A build, an edit or a picture can take a minute. Wait for it inside the script and look at the picture there too, because each time you come back the whole chat is sent again:

    // @exec: {"yield_time_ms":600000}
    let r = await tools.exec_command({cmd, yield_time_ms:30000}), out = r.output;
    while (r.session_id) { r = await tools.write_stdin({session_id:r.session_id, chars:"", yield_time_ms:60000}); out += r.output }
    text(out); image(await tools.view_image({path}))

## TEXT

One line per part. Meters, degrees, Z up, .5 not 0.5. Write only what is asked for: no floor, light, camera or color unless wanted.
[Name:] SHAPE words | step | step ...

SHAPE (round ones are smooth as they are)
 cube WxDxH  sphere rR  cylinder rR hH  cone rBOTTOM TOP hH  torus rRING TUBE  plane WxD
 lathe r,z r,z ...  outline turned around Z, closed to the axis; a ring if it ends where it began
 prism x,y x,y ... hH  outline, z from -H/2 to H/2; prism y x,z x,z ... hH  upright, along y; prism x y,z y,z ... hH  along x
 tube x,y,z x,y,z ... rR  pipe along points; r.01,.03,.01  thicker and thinner on its way; r.02x.004  flat: .02 to the side, .004 up
   in these three a point in brackets is the middle of an arc: 1,0 (1.2,.5) 1,1
 text "Hi" SIZE extrude E    copy Name  without its children
 fill DEPTH MATERIAL  what is in a cup, glass or pot: indented under it, or: fill Cup DEPTH; fill 66% is two thirds full. whisky wine beer tea coffee cola milk juice oil soil; water if left out
 uneven like real ones, with materials of their own unless others are given:
 planks WxD wide .12 gap .003  boards along their longer side, or: y, each as long as it is with long 0; tops at height 0    pillow WxDxH    book WxDxH, books WxDxH  a row that fills that space
 plant hH  for a pot; plant fig hH leaves 40, or monstera palm snake olive    branch hH  dry, for a vase    tree hH, or tree spruce hH, pine birch olive    bush hH or WxDxH  also a hedge    rock WxDxH    ice .04
 hills WxDxH  land with a shore at height 0, or mountains
 leaf LxW  from its stem at at along +X    spoon .14  fork .19  knife .22  along X, +X in front    napkin WxL  folded    towel WxLxH
 sofa WxDxH  2.1x.95x.85, looks to -Y; narrow, .9x.9x.85, an armchair. A pillow that is on it leans at its back by itself: Rust: pillow .5x.5x.16 at -.6 0 on Sofa rot 0 0 9 linen #a9664a    room WxDxH  walls .15 thick, ceiling and skirting around that space, without a floor, which is at at; cut windows into it
words, in any order
 at X Y Z  the center, 0 0 0 if left out; lathe, prism and tube are moved by it. at 1 2; 3 4; 5 6  a copy at each of these places
 on 0 | on Name  stands on that, also if a step turns it; its at X Y don't count from Name; a Z, also in its steps, is how high above that its center is
 rot X Y Z    scale 1 .5 1    x | y  lies along that axis (cylinder, cone, torus, lathe)    sides 6  a hexagon, one corner at +X
 from X Y Z to X Y Z  instead of at and h, for cylinder and cone
 ±1  one on each side: at ±1 ±.5 0 makes 4
 x6 ring R  around at, its +X outward (upright for cylinder x) | x5 step X Y Z  a row, the first at at | x3x3 step X Y centered  a grid, its middle at at
 x40 scatter WxD gap G scale .7..1.3 rot 0..360  at random around at
   Leg_{1} numbers the names of copies from 1, Tile_{row}_{col} from 0
 #c22 metal rough .4  or black leather, brushed brass, or the name of a material    oak/walnut/Red  copies and boards take them in turn, a grid like a chessboard
steps, done in order, leave one closed solid; ± and copies work in them too
 add SHAPE | cut SHAPE | keep SHAPE  with at in the same coordinates; a lathe's or prism's from the 0 0 0 of its points. A row of boards is cut like one wall
 hole rR [at X Y]  through everything, along z; hole y rR at X Y Z; hole WxD; depth D if not through
 bevel WIDTH seg N vertical top bottom left right front back  these edges, or all sharp ones
 shell WALL open top|bottom|front|...|closed  a pipe: open top bottom; floor .015  a thicker bottom
 mirror x    rot X Y Z | move X Y Z  the finished part: build it around 0 0 0, then turn and place it
 noise 3 size 12  bumps 3 high and about 12 wide: hills on plane 60x60 (clear 8 keeps its middle flat), a low-poly rock from icosphere r.5 flat
 puff H  its flat sides swell out like a cushion's, of cloth the two largest. A thin prism that swells a lot becomes a carved figure, thick where it is wide; a horse's head .06 high: prism y OUTLINE h.003 | puff .0075 | add sphere ... | melt .001; a mane: a row of arcs in OUTLINE
 arc R  the letters of a text on a circle
 melt R  its parts flow into each other like clay, the corners between them as round as R: a cup and its handle, an animal, a figure
 pile .015  hairs on its top, none under what lies there: a rug; grass with .08, a meadow with .3, a wood on hills with 12
also after | : mods Bevel(width .02, segments 3), Array(count 4)   keys rot 1:0 60:360 loop   parent Name   hidden

Indented under a part = its child: at is relative to the parent, and its copies have it too. Folder/ = a collection.
material Red: #c22 rough .6  also glass 1.5, glow 2, glow 2..9 (differs per copy), alpha .5, image "oak.png"
material Oak: oak rough .4, or wood #b98a56  one word gives a real texture, in any color: oak walnut pine birch maple cherry mahogany teak ebony boxwood rosewood
 fabric velvet denim leather linen (lets light through) paper cardboard cork plaster concrete marble granite slate stone brick tiles
 shingles (roof) asphalt soil sand rust clay terracotta porcelain bark grass leaf lake (calm) water (the sea) juice gold steel brass
 brushed (metal) painting (for a frame); wood and leather fit what they are on; wood .5 is half as coarse, bump 2 twice as deep. Wood is varnished with rough .3, bare with .55; worn is scratched, rubbed at its edges and a bit dusty
 any of them with a pattern, its color and its size: wool #eee diamonds #222 .3, or stripes checks gingham plaid dots zigzag
world #89a .6, or sky 30 rot 90 clouds .3  a fine day, the sun 30 high on the side of +Y (rot 0: +X); sky 16 onto Sofa  where it falls on that, also through a window
 or image "sky.hdr" .6, or one that Blender has: image sunset|courtyard|forest|city|interior|studio|night .6
light sun 3    light point 100 at X Y Z    light area 200 size 2x1 | spot 200 cone 45  at X Y Z aim Name
camera 35 aim Name  frames it; or give at X Y Z; dof Name 2.8, or dof .8 2.8 for 80 cm away, blurs the rest
scene 1920x1080 cycles 64 samples frames 1-120 @24fps
The exposure fits the light by itself, so lights only count beside each other.

To change a file, write lines about what is in it, with only what gets different:
 Table: at 0 0 1 size 2x1x.1 Oak | hole r.1
 Lamp, Chair_*, Kitchen/*: scale 1 1 1 | mods Bevel(width .05), -Array    sets or adds the Bevel; Kitchen/* is all in that folder
 - Name   - Folder/   deletes. A new name adds. For another shape: - Vase, then Vase: SHAPE words

This page is enough for most work. Only constraints and node trees need another one: `blendpeek syntax more`. Other commands: `blendpeek --help`. For what is missing here, such as rigging, sculpting or simulation, there is Python: `blendpeek run room.blend 'CODE'`. `bpy`, `D` (bpy.data) and `C` (bpy.context) are there, the file is saved by itself, and the answer says what is different.
