# The pictures

Three Blood programs draw most of the pictures for this list, and a Python script draws the cover. The Blood programs use only Blood's standard library, and work out the 3D shapes, the lighting, the lettering and the PNG files themselves.

## The glossy lettering

The first cover, no longer used on the front page.

![awesome blood, with the second word in glossy, dripping red](cover.png)

[src/cover.blood](src/cover.blood) puffs the letters up like balloons, hangs drips from them and lights the result. You need Blood 0.0.28. From this folder:

```sh
blood build src/cover.blood -o cover
./cover cover.png 2560 banner
```

The number is the width. Use `social` in place of `banner` for a 2:1 version.

## The cover and link preview

![Awesome Blood, with the second word made of blood cells and dripping](social-preview.png)

The picture at the top of the list, and the one that shows when someone shares a link to it. [social_preview.py](social_preview.py) draws it in Python, with cells and lighting that follow the Blood program below. From this folder:

```sh
pip install numpy pillow scipy
python3 social_preview.py social-preview.png
```

The list picks up a new version by itself, but the link preview doesn't: upload it under Settings, Social preview.

## The blood cells

![A drop made of 246 blood cells: 133 dark, 105 red and 8 gray](blood-cells.png)

A Blood program that draws one blood cell for each open-source project we tried on Blood 0.0.27 on 30 December 2026: 133 failed, 105 compiled (33 of them after `blood pkg update`) and 8 ran out of time. Some of the 133 were already broken before 0.0.27.

To draw it:

```sh
blood build src/bloodcells.blood -o bloodcells
mkdir -p frames
./bloodcells frames 1920 4 240 1 240
```

That writes the finished picture to `frames/00240.png`. The numbers are the width, the smoothing (4 is slow and clean, 2 is quick), the first frame, the step and the last frame.

For the 8-second animation, draw every frame, then join them with [ffmpeg](https://ffmpeg.org):

```sh
./bloodcells frames 1920 2 0 1 239
ffmpeg -framerate 30 -i frames/%05d.png -frames:v 240 -c:v libx264 -crf 16 -pix_fmt yuv420p blood-cells.mp4
```

To show your own numbers, change `PASSED`, `TIMED_OUT` and `TOTAL` at the top of [the program](src/bloodcells.blood), and the words in `frame`.

## The release clip

![70 projects, 0.0.29 to 0.0.30: 41 pass with no changes, 29 pass after an update and 0 stopped passing, in dripping red numbers](release.png)

[src/release.blood](src/release.blood) draws an 8.5-second clip for a new Blood release: what happened to the projects on our list that passed on the version before it. To draw the one for 0.0.30:

```sh
blood build src/release.blood --release -o release
mkdir -p frames
./release frames 1920 0 1 254 0.0.30 0.0.29 41 29 0
ffmpeg -framerate 30 -i frames/%05d.png -c:v libx264 -crf 16 -pix_fmt yuv420p release.mp4
```

The numbers are the width, the first frame, the step and the last frame. Then come the two versions, and how many projects pass with no changes, pass after `blood pkg update` and don't pass. These are from [our 0.0.30 report](https://exploreblood.com/releases/0.0.30/). One run draws one frame at a time, so start several with different first frames and a bigger step to use more of your processor.

Frame 165, where the numbers have settled, is the picture on each [release page](https://exploreblood.com/releases/). The weekly check draws a new one when the numbers change, and [release_picture.py](../scripts/release_picture.py) packs it.

## The whale on the home page

`whale-dark-1600.webp` and `whale-dark-2560.webp` show the whale from the [map](../map/README.md) on 1 January 2027, in the dark and without labels. The weekly map doesn't redraw them.

A copy of [the map's program](../map/src/main.blood) drew them, with one more function that leaves out the words and moves the camera. That function isn't in this repository.

`whale-loop.webm` and `whale-loop.mp4` are the same whale, swimming: 12 seconds, with two strokes of the tail and one of the fins. It moves the way it does on the live map, a little faster. They have no sound, and start from `whale-dark-1600.webp`. The home page loads one of them after everything else.

## Lettering

`glyphs.txt` holds letter shapes from [Inter](https://github.com/rsms/inter), under the [SIL Open Font License](INTER-LICENSE.txt). [make_glyphs.py](make_glyphs.py) made it.
