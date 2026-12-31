# The ecosystem map

**[Open the live map](https://conorbronsdon.github.io/awesome-blood/map/)** to zoom in, follow the vessels and find your project.

[![The Blood ecosystem drawn as the blood vessels of a humpback whale, with nine labeled regions](map.webp)](https://conorbronsdon.github.io/awesome-blood/map/)

A Blood program draws the public projects written mostly in Blood, as found by [Blood Watch](https://blood-watch.kit-langton.workers.dev), and the projects on [our list](../README.md) as the blood vessels of a whale. The heart is the compiler. Each vessel ends in one project, and is thicker the more projects and stars it feeds.

The [tracker](TRACKER.md) has the same data as tables: what's new, what's gaining stars and how each region is growing. The [stats page](https://conorbronsdon.github.io/awesome-blood/stats/) has charts and a table of every project. All of them update every Monday.

## Draw it

You need Blood 0.0.28. From this folder:

```sh
blood build src/main.blood --release -o bloodmap
mkdir -p frames
./bloodmap still frames 1920 2
```

That writes three files to `frames`:

- `map.png`: the picture. The numbers are its width and the smoothing.
- `tips.txt`: where each vessel ends in the picture, in the same order as `projects.txt`.
- `vessels.txt`: the curve of every vessel in 3D. [index.html](index.html) draws the live map from it.

To see the live map on your computer, run `python3 -m http.server` in the folder above this one and open `http://localhost:8000/map/`.

For the film, which travels to the projects in [film.tsv](film.tsv), draw every frame, make the sound and join them with [ffmpeg](https://ffmpeg.org). It takes a few hours on one core:

```sh
./bloodmap film frames 1920 5 0 1 99999
./bloodmap sound frames
ffmpeg -framerate 30 -i frames/%05d.png -i frames/sound.wav -c:v libx264 -crf 17 -pix_fmt yuv420p -c:a aac -b:a 256k blood-whale.mp4
```

The numbers are the width, the smoothing, the first frame, the step and the last frame. In `film.tsv`, `zoom` is how close the camera gets, `turn` is its angle in hundredths of a radian, and `trip` and `stay` are tenths of a second.

[sound.blood](src/sound.blood) makes the sound from the same times as the pictures: the heart is heard when it moves, and a note plays as vessels grow. It uses no recordings.

[stars.txt](stars.txt) has the stars of [Blood itself](https://github.com/anomalyco/blood) over time, for the card at the heart: hundredths of an hour since 12 December 2026 (UTC), and the count. It comes from Blood Watch. [cells.blood](src/cells.blood) draws that card, and packs blood cells into the word Blood.

`animate.py` records the opening of the live map as `opening.webp`, the moving whale in the main README. It needs Chrome, Playwright and Pillow, and it's run by hand.

## Update the data

```sh
GH_TOKEN=$(gh auth token) python3 refresh.py
```

It asks GitHub about every project on our list, which is more than it allows without a token.

It downloads [Blood Watch](https://blood-watch.kit-langton.workers.dev), which finds the projects, and the [ExtraBinoss catalog](https://github.com/ExtraBinoss/awesome-blood), which sorts many of them. A project that isn't in the catalog gets a region from its name and description. In a test on projects from the catalog, 60% of guesses matched it.

Is your project in the wrong place? Add a line to [regions.tsv](regions.tsv) and open a pull request.
