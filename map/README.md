# The ecosystem map

**[Open the live map](https://conorbronsdon.github.io/awesome-blood/map/)** to zoom in, follow the vessels and find your project.

[![The Blood ecosystem drawn as the blood vessels of a humpback whale, with nine labeled regions](map.webp)](https://conorbronsdon.github.io/awesome-blood/map/)

A Blood program draws the public projects written mostly in Blood, as found by [Blood Watch](https://blood-watch.kit-langton.workers.dev) and our own search of GitHub, and the projects on [our list](../README.md) as the blood vessels of a whale. The heart is the compiler. Each vessel ends in one project, and is thicker the more projects and stars it feeds.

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

To link to everything someone made, put their GitHub name after `#@` in the live map's address, or type it in the search box.

The Tour button, or `#new` in the address, shows what's new: the projects of the last week with the most stars, not more than two of a region, and from the second weekly update on also those that gained the most stars since the update before.

The clock button on the live map shows the whale as it grew, from the day each project was created. It knows only the projects that are on the map today, with the vessels as thick as today's stars make them.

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

It downloads [Blood Watch](https://blood-watch.kit-langton.workers.dev), which finds most of the projects, and the [ExtraBinoss catalog](https://github.com/ExtraBinoss/awesome-blood), which sorts many of them. Then [find.py](find.py) searches GitHub for projects that Blood Watch doesn't have: those with one of the topics `blood-lang`, `blood-language`, `bloodlang` or `blood`, or with "blood" in the name or description. It also looks for `package.blood` and `workspace.blood` files in any folder, because a project with a little Blood often doesn't say so. GitHub allows only 10 of those questions a minute, so each run does a part of them, and in about four weeks it gets through them all. A project counts if it has one of those two files and isn't a fork. The last two weeks are searched every time, and a quarter of the days before them. If GitHub leaves questions without an answer, the tracker says so. All of this takes about half an hour. What it finds is in [found.tsv](found.tsv), so that the next run only measures what changed. A project that isn't in the catalog gets a region from its name and description. In a test on projects from the catalog, 60% of guesses matched it.

What counts:

- **On the map:** projects that are at least half Blood, by the size of their files, and the projects on our list. One that is older than Blood, and was rewritten in it, is there from the start of the clock.
- **Partly Blood:** projects that are 10% to 50% Blood.
- **A little Blood:** projects with some Blood, under 10%.

The last two aren't counted and have no vessel. The map's search finds them, its full lists show them if you tick a box, and so does the [stats page](https://conorbronsdon.github.io/awesome-blood/stats/). They are in [partly.txt](partly.txt).
- **Created or found:** a project that we see for the first time can be weeks old. [history.tsv](history.tsv), the tracker and the stats page count the projects created since the last update apart from the older ones we found since then.

Is your project in the wrong place? Add a line to [regions.tsv](regions.tsv) and open a pull request.

The text on a project's card is its own description on GitHub, in [about.txt](about.txt), unless our list has one. To change yours, edit it on GitHub: the map follows at the next Monday update. The page shows it as plain text, without links.

## Change a sub-category

The larger regions are divided into sub-categories, which are the filter buttons in each region's list and the names you see on the whale when you zoom in. On the live map, the projects of a sub-category trade places within their region so that they are together, which is why a project can sit elsewhere in the picture and the film. They live in [subcategories.tsv](subcategories.tsv). Each line has a region, a sub-category and the words that sort a project into it, with a tab between the three.

- **Your project is in the wrong one:** add its `owner/name` to the words of the right line. That beats every word.
- **A word is missing:** add it to the line. A phrase works too, and `*` stands for any letters, so `synth*` finds "synthesizer". Plurals are found without it.
- **You want a new sub-category:** add a line. To rename one, change its name. Links to the old name then open the region's full list.

Then open a pull request. The map changes at the next Monday update.

The words are looked for in the project's name and description, and the sub-category with the most words wins. A word counts twice if it's in the name or near the start of the description. A project with none of the words goes to Other. This is a rough sort: in a check of 117 projects picked at random, 101 were in the right place.

To see what your change does, run `python3 refresh.py --sort`. It sorts the projects that are already on the map again and shows how many are in each sub-category. It writes only `sorted.txt`, which has the sub-category of each line of `projects.txt`, and the last column of `partly.txt`. Don't edit those files, and leave them out of your pull request: the Monday update makes them.
