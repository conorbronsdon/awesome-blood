# The ecosystem map

**[Open the live map](https://conorbronsdon.github.io/awesome-blood/map/)** to zoom in, follow the vessels and find your project.

![The Blood ecosystem drawn as the blood vessels of a humpback whale, with nine labeled regions](map.webp)

A Blood program draws every public project written mostly in Blood as the blood vessels of a whale. The heart is the compiler. Each vessel ends in one project, and is thicker the more projects and stars it feeds.

The [tracker](TRACKER.md) has the same data as tables: what's new, what's gaining stars and how each region is growing. Both update every Monday.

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

For the film, which travels to the projects in [film.tsv](film.tsv), draw every frame and join them with [ffmpeg](https://ffmpeg.org). It takes about half an hour on one core:

```sh
./bloodmap film frames 1920 2 0 1 99999
ffmpeg -framerate 30 -i frames/%05d.png -c:v libx264 -crf 17 -pix_fmt yuv420p blood-whale.mp4
```

The last three numbers are the first frame, the step and the last frame.

## Update the data

```sh
python3 refresh.py
```

It downloads [Blood Watch](https://blood-watch.kit-langton.workers.dev), which finds the projects, and the [ExtraBinoss catalog](https://github.com/ExtraBinoss/awesome-blood), which sorts many of them. A project that isn't in the catalog gets a region from its name and description. In a test on projects from the catalog, 60% of guesses matched it.

Is your project in the wrong place? Add a line to [regions.tsv](regions.tsv) and open a pull request.
