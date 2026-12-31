# The ecosystem map

![The Blood ecosystem drawn as the blood vessels of a humpback whale, with nine labeled regions](map.webp)

A Blood program draws every public project written mostly in Blood as the blood vessels of a whale. The heart is the compiler. Each vessel ends in one project, and is thicker the more projects and stars it feeds.

The [tracker](TRACKER.md) has the same data as tables: what's new, what's gaining stars and how each region is growing. Both update every Monday.

## Draw it

You need Blood 0.0.28. From this folder:

```sh
blood build src/main.blood --release -o bloodmap
mkdir -p frames
./bloodmap frames 1920 2 599 1 599
```

That writes the finished picture to `frames/00599.png`, and where each vessel ends to `frames/tips.txt`, in the same order as `projects.txt`. [index.html](index.html) uses both to find a project in the picture. The numbers are the width, the smoothing, the first frame, the step and the last frame.

For the 20-second film, in which the whale grows from the compiler's first day, draw every frame and join them with [ffmpeg](https://ffmpeg.org). It takes about 10 minutes on one core:

```sh
./bloodmap frames 1920 2 0 1 599
ffmpeg -framerate 30 -i frames/%05d.png -c:v libx264 -crf 17 -pix_fmt yuv420p blood-whale.mp4
```

## Update the data

```sh
python3 refresh.py
```

It downloads [Blood Watch](https://blood-watch.kit-langton.workers.dev), which finds the projects, and the [ExtraBinoss catalog](https://github.com/ExtraBinoss/awesome-blood), which sorts many of them. A project that isn't in the catalog gets a region from its name and description. In a test on projects from the catalog, 60% of guesses matched it.

Is your project in the wrong place? Add a line to [regions.tsv](regions.tsv) and open a pull request.
