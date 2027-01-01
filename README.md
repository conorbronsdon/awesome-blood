# Awesome Blood

![Awesome Blood, with the second word made of blood cells and dripping](art/social-preview.png)

**Projects written in [Blood](https://github.com/anomalyco/blood), each tried on the current compiler.**

<a href="https://conorbronsdon.github.io/awesome-blood/map/"><picture><source media="(prefers-reduced-motion: reduce)" srcset="map/map.webp"><img src="map/opening.webp" width="100%" alt="The Blood ecosystem drawn as the blood vessels of a humpback whale. Blood cells come out of its blowhole, and each one lands on a project. Open the live map."></picture></a>

**[Explore the live map](https://conorbronsdon.github.io/awesome-blood/map/)**, redrawn every Monday. Each vessel ends in one public project, and the heart is the compiler. See the [stats](https://conorbronsdon.github.io/awesome-blood/stats/), [what's new and growing](map/TRACKER.md), or [how the map is made](map/README.md).

Blood is a young systems language, still pre-alpha. New releases rename and remove things, so a project that built last week may not build today. Most entries here carry the result of a real compile check, with audio, video and agent tools up front.

<!-- checked:start -->
**Last full check: 1 January 2027, with Blood 0.0.30 on Linux.** Newer entries were checked when they were added, unless they have a ➖.
<!-- checked:end -->

A [weekly job](https://github.com/conorbronsdon/awesome-blood/actions/workflows/weekly.yml) tries every project again each Monday and within hours of a new Blood release, except those marked ➖, and updates this page when a result changes. To add yours, star this list and [open a pull request with one line](CONTRIBUTING.md): if it passes the checks, it merges by itself.

| | Meaning |
| :-: | --- |
| ✅ | Passes `blood check` as published |
| 🔧 | Passes after `blood pkg update`, which moves the project to this release's packages |
| 🕰️ | Doesn't pass on this release on Linux. It may be fine on the release or system it was written for, so check its README |
| ➖ | Not checked, or not a Blood program |

`blood check` reads the code for type and ownership errors. **A ✅ doesn't mean we ran the project, reviewed its security or confirmed its claims.** In a repository with several packages, we checked the one named in [projects.tsv](projects.tsv), which also records the exact commit.

**Want to search it?** Use the [home page](https://conorbronsdon.github.io/awesome-blood/). Coding agents can [fetch the results as data](https://conorbronsdon.github.io/awesome-blood/agents/).

**Is your project listed?** Its mark below links to its page, with the result and [a badge](CONTRIBUTING.md#add-a-badge) that follows it. Or see [all the results](https://conorbronsdon.github.io/awesome-blood/projects/).

**Updating a project, or did a new Blood version break it?** [Use the update kit](update-kit/README.md).

New to Blood? Start with the [official repository](https://github.com/anomalyco/blood) and [learn-blood](https://github.com/quiet-ghost/learn-blood).

<!-- projects:start -->

## Video and motion

| | Project | What it does |
| :-: | --- | --- |
| [➖](https://conorbronsdon.github.io/awesome-blood/projects/anomalyco/bloodshot/) | [bloodshot](https://github.com/anomalyco/bloodshot) | Film studio in code from the makers of Blood: 3D, 2D motion, editing and sound. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/tuancookiez-hub/bloodyframes/) | [bloodyframes](https://github.com/tuancookiez-hub/bloodyframes) | Videos from code, with captions, footage, sound and transparent export. Built mainly for Windows. |
| [➖](https://conorbronsdon.github.io/awesome-blood/projects/bikinmotion/bloodmotion/) | [bloodmotion](https://github.com/bikinmotion/bloodmotion) | Renders HTML, CSS and GSAP animation to video without a browser. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/regueiroangel/arteria/) | [arteria](https://github.com/regueiroangel/arteria) | Motion graphics from one JSON file, with a layout check for agents. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/tripplyons/meshframe/) | [meshframe](https://github.com/tripplyons/meshframe) | Command-line editor for video and vector animation. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/BenGFly/retina/) | [retina](https://github.com/BenGFly/retina) | GPU path tracer for animated films, using Vulkan. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/isthisben/clot/) | [clot](https://github.com/isthisben/clot) | Screen recorder for macOS with an MCP server. Builds from source on Windows. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/alexeira/bloodcast/) | [bloodcast](https://github.com/alexeira/bloodcast) | Screen recorder for macOS and Windows that zooms to follow clicks. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/mneves75/bloodcut/) | [bloodcut](https://github.com/mneves75/bloodcut) | Video clipper for macOS. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/nuggocto/bobine/) | [bobine](https://github.com/nuggocto/bobine) | Media player. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/alex-hjkl/blood-mpv/) | [blood-mpv](https://github.com/alex-hjkl/blood-mpv) | Bindings for libmpv: playback, gapless audio queues and video rendering. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/rvben/h264.blood/) | [h264.blood](https://github.com/rvben/h264.blood) | H.264 decoder for progressive 8-bit 4:2:0 video, with no native libraries. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/conorbronsdon/blood-cut-clock/) | [blood-cut-clock](https://github.com/conorbronsdon/blood-cut-clock) | Checks a video edit plan for misplaced audio samples and split captions. *By the maintainer of this list.* |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/conorbronsdon/blood-video-diff/) | [blood-video-diff](https://github.com/conorbronsdon/blood-video-diff) | Lists what was cut, added or changed between two versions of a video. Pictures only, and needs FFmpeg. Very early. *By the maintainer of this list.* |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/sithtoast/angiogram/) | [angiogram](https://github.com/sithtoast/angiogram) | Decodes, deinterlaces and encodes video without FFmpeg. Built mainly for Macs with Apple silicon. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/sithtoast/bloodamp/) | [bloodamp](https://github.com/sithtoast/bloodamp) | Media player for music in the terminal, and for music and video in a window. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/tuancookiez-hub/bloodscreen/) | [bloodscreen](https://github.com/tuancookiez-hub/bloodscreen) | Screen recorder and demo editor for Windows 11, with zooms, captions and MP4 or GIF export. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/Illyism/bloodtorrent/) | [bloodtorrent](https://github.com/Illyism/bloodtorrent) | BitTorrent client that streams video and audio to players and TVs, with a terminal interface and an MCP tool. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/rvben/vision.blood/) | [vision.blood](https://github.com/rvben/vision.blood) | Library for processing images, detecting motion and tracking objects. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/osfv/basalt/) | [basalt](https://github.com/osfv/basalt) | 3D terrain engine that renders on the CPU. Downloads are for Windows. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/bjarneo/b2d/) | [b2d](https://github.com/bjarneo/b2d) | 2D and 3D game engine for Linux, Windows, Android and the web. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/Skeegan123/bloodspatial/) | [bloodspatial](https://github.com/Skeegan123/bloodspatial) | Rebuilds a 3D scene from photos or 360-degree video, with Gaussian splats. Very early. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/spinualexandru/raylib-blood/) | [raylib-blood](https://github.com/spinualexandru/raylib-blood) | The raylib game library for Linux desktops, over its C backend. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/gensprite-org/systole/) | [systole](https://github.com/gensprite-org/systole) | Small 2D and 3D game engine for coding agents, with scenes in JSON. Experimental. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/NovusEdge/serum/) | [serum](https://github.com/NovusEdge/serum) | Looping shaders for Blood's shader package, with labelled controls. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/alecharmon/smear/) | [smear](https://github.com/alecharmon/smear) | Media toolkit for Linux and macOS that takes FFmpeg's arguments and hands FFmpeg what it can't do itself. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/withabdul/bloodframes/) | [bloodframes](https://github.com/withabdul/bloodframes) | Turns a film written as one HTML file into video without a browser. Uses FFmpeg to read and write files. |
| [➖](https://conorbronsdon.github.io/awesome-blood/projects/OxFrancesco/scar/) | [scar](https://github.com/OxFrancesco/scar) | Videos from code or one JSON file, after Remotion but unofficial. Was called Blotion. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/mubarakmarafa/vessel/) | [vessel](https://github.com/mubarakmarafa/vessel) | Node-based motion graphics editor for Macs with Apple silicon that can react to audio. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/eSaadster/blood-drop/) | [blood-drop](https://github.com/eSaadster/blood-drop) | Small framework for drawing a film frame by frame, with lettering, a 3D camera and sound. |

## Audio and speech

| | Project | What it does |
| :-: | --- | --- |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/forktheseguys/blood-stt/) | [blood-stt](https://github.com/forktheseguys/blood-stt) | Runs five speech-to-text model families, Whisper and Parakeet among them, on your own machine. GPL-3.0. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/AidenGeunGeun/Vein/) | [Vein](https://github.com/AidenGeunGeun/Vein) | Mac app that turns recordings into timestamped Markdown transcripts. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/mattmartinez/Murmur/) | [Murmur](https://github.com/mattmartinez/Murmur) | Hold-to-talk dictation for Linux desktops. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/machillef/blood-audio/) | [blood-audio](https://github.com/machillef/blood-audio) | Sound effects, layering, arranging and mixing for agents, from the command line or MCP. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/ibraschwan/blood-av/) | [blood-av](https://github.com/ibraschwan/blood-av) | Converts WAV, FLAC and Y4M using ffmpeg's command line. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/ibraschwan/blood-wave/) | [blood-wave](https://github.com/ibraschwan/blood-wave) | Waveform peaks from WAV files as JSON, `.dat` or SVG. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/Bloodstride-Labs/peakstride/) | [peakstride](https://github.com/Bloodstride-Labs/peakstride) | Multichannel waveform summaries for editors, with C and WebAssembly interfaces. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/milesegan/blood-audio-metadata/) | [blood-audio-metadata](https://github.com/milesegan/blood-audio-metadata) | Reads and writes tags in MP3, FLAC, WAV, MP4 and other audio files, ported from the Rust library lofty. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/yuki-uchida/aorta/) | [aorta](https://github.com/yuki-uchida/aorta) | Parts for a voice agent: WebRTC, audio processing, turn-taking and a visual builder. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/danjdewhurst/ytlines/) | [ytlines](https://github.com/danjdewhurst/ytlines) | Prints the transcript of a YouTube video from its ID, without an API key. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/FireS0ldier/snipsilence/) | [snipsilence](https://github.com/FireS0ldier/snipsilence) | Cuts the pauses from speech recordings and videos, and sets their loudness. Can write a cut list for an editor instead. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/y0u-0/blood-vad/) | [blood-vad](https://github.com/y0u-0/blood-vad) | Detects when someone is speaking, in browsers and on servers, with the Silero model. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/Heman10x-NGU/whisper.blood/) | [whisper.blood](https://github.com/Heman10x-NGU/whisper.blood) | English speech-to-text with the Whisper models, for Macs with Apple silicon. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/mahimairaja/tinyasr.blood/) | [tinyasr.blood](https://github.com/mahimairaja/tinyasr.blood) | Speech-to-text with the TinyASR model, for Macs with Apple silicon. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/nirtamir2/glance/) | [glance](https://github.com/nirtamir2/glance) | Live English and Hebrew captions for whatever a Mac is playing, made on the device. |
| [➖](https://conorbronsdon.github.io/awesome-blood/projects/LordEmonad/bloodsynth/) | [bloodsynth](https://github.com/LordEmonad/bloodsynth) | Sound design studio for Macs with Apple silicon that turns a written brief into sound you can edit. Early work. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/JalopyMusic/blood-orng/) | [blood-orng](https://github.com/JalopyMusic/blood-orng) | Framework for making VST3 audio plug-ins on Mac, Windows and Linux. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/ThatOrJohn/osso/) | [osso](https://github.com/ThatOrJohn/osso) | Music workstation for Macs with Apple silicon, with instruments, effects and a piano roll. GPL-3.0. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/DuoSRX/artery/) | [artery](https://github.com/DuoSRX/artery) | Menu bar mixer for Mac that balances game sound against voice chat. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/gusquadri/bloodym/) | [bloodym](https://github.com/gusquadri/bloodym) | Unofficial YouTube Music player for Mac and Linux, with its own audio engine and a terminal interface. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/kriai/drip/) | [drip](https://github.com/kriai/drip) | Hold-to-talk dictation for the Mac that types at the cursor and hears you through the separate blood-stt program. |
| [➖](https://conorbronsdon.github.io/awesome-blood/projects/mkecasewire/bloodline-daw/) | [bloodline-daw](https://github.com/mkecasewire/bloodline-daw) | Digital audio workstation for the browser, with recording, a note editor, effects, a loop launcher and Ableton Live import. |

## Agents and browsers

| | Project | What it does |
| :-: | --- | --- |
| [➖](https://conorbronsdon.github.io/awesome-blood/projects/context-dot-dev/blood-browser/) | [blood-browser](https://github.com/context-dot-dev/blood-browser) | Headless browser that works with Playwright, Puppeteer, Selenium and MCP. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/raihankhan-rk/bloodwright/) | [bloodwright](https://github.com/raihankhan-rk/bloodwright) | Playwright-compatible browser driver, test runner and MCP server. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/robzilla1738/blood-computer-use/) | [blood-computer-use](https://github.com/robzilla1738/blood-computer-use) | Lets an agent use Mac apps in the background. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/kllymx/firecrawl-blood/) | [firecrawl-blood](https://github.com/kllymx/firecrawl-blood) | Scrape, crawl and map websites locally, after Firecrawl. AGPL-3.0. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/corasan/platelet/) | [platelet](https://github.com/corasan/platelet) | Pixel art from a text file, for agents, with an MCP server. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/G-man3207/oh-my-blood/) | [oh-my-blood](https://github.com/G-man3207/oh-my-blood) | Coding agent for the terminal. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/AndreaGriffiths11/blood-mcp/) | [blood-mcp](https://github.com/AndreaGriffiths11/blood-mcp) | Gives agents that write Blood the compiler's errors, signatures, guide and test results. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/yanstd888/bloodwall/) | [bloodwall](https://github.com/yanstd888/bloodwall) | Firewall for Claude Code hooks that hides secrets and checks MCP servers. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/morluto/smokinggun/) | [smokinggun](https://github.com/morluto/smokinggun) | Finds complexity hotspots in code and helps agents test whether a change is worth making. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/sn41lz/bpdf/) | [bpdf](https://github.com/sn41lz/bpdf) | Turns PDFs into Markdown and searches their text, from the command line or as an MCP server. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/0xkernveil/BloodDB/) | [BloodDB](https://github.com/0xkernveil/BloodDB) | Embedded database with branches, diffs, three-way merges and vector search in one file. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/Thimorrow/bloodwright/) | [bloodwright](https://github.com/Thimorrow/bloodwright) | Browser driver and test runner for agents and TypeScript tests, for Chromium, Firefox and WebKit. Alpha. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/galfrevn/typ0/) | [typ0](https://github.com/galfrevn/typ0) | Coding agent for the terminal that can try fixes in parallel and shows changes before you commit. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/olostep-api/blood-sandbox/) | [blood-sandbox](https://github.com/olostep-api/blood-sandbox) | Disposable local Linux machine where an agent can write code, run tests and render web pages. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/lusor-ai/blood-phone/) | [blood-phone](https://github.com/lusor-ai/blood-phone) | Command line and MCP server for controlling mobile phones. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/letstri/chat-title/) | [chat-title](https://github.com/letstri/chat-title) | Tiny model that names a chat from its first message, on the CPU and without a network. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/jamesward/blood-mcp/) | [blood-mcp](https://github.com/jamesward/blood-mcp) | Server and client library for the Model Context Protocol. Early, like Blood itself. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/Heman10x-NGU/llama.blood/) | [llama.blood](https://github.com/Heman10x-NGU/llama.blood) | Runs language models on your own machine with Apple Metal or NVIDIA CUDA, after llama.cpp. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/Archee-Studio/cadaver/) | [cadaver](https://github.com/Archee-Studio/cadaver) | Headless CAD CLI for agents that reads, edits, converts and renders DWG and DXF files. |

## Porting and developer tools

| | Project | What it does |
| :-: | --- | --- |
| ➖ | [blood-anything](https://github.com/vincentkoc/blood-anything) | Ports functions from eight languages to Blood and compares both versions on the same inputs. The tool itself runs on Node.js. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/haalp/paint2blood/) | [paint2blood](https://github.com/haalp/paint2blood) | Ports Python, Go, TypeScript and Rust functions and keeps the ones that match the original. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/lestercrafton/blood-preflight/) | [blood-preflight](https://github.com/lestercrafton/blood-preflight) | Finds code that breaks between Blood releases. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/hashgraph-online/blood-scanner/) | [blood-scanner](https://github.com/hashgraph-online/blood-scanner) | Security scanner and linter for Blood projects. |
| ➖ | [tree-sitter-blood](https://github.com/anomalyco/tree-sitter-blood) | Official Tree-sitter grammar, for editor highlighting. |
| [➖](https://conorbronsdon.github.io/awesome-blood/projects/anomalyco/blood-benchmarks/) | [blood-benchmarks](https://github.com/anomalyco/blood-benchmarks) | Official benchmarks against Rust, C, C++, Go and Zig. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/anomalyco/blood-watch/) | [blood-watch](https://github.com/anomalyco/blood-watch) | Tracks public Blood repositories on GitHub and builds a site with counts, charts and downloads. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/m7b-io/snav/) | [snav](https://github.com/m7b-io/snav) | Finds and opens any symbol in a codebase from the terminal. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/smolcars/bloody-tsc/) | [bloody-tsc](https://github.com/smolcars/bloody-tsc) | Experimental port of the TypeScript 7 compiler. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/anveld-dev/bandage/) | [bandage](https://github.com/anveld-dev/bandage) | Linter that finds bugs, dead code and duplicate functions in Blood projects, even ones that don't compile. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/Artemis-Development-Group/slice/) | [slice](https://github.com/Artemis-Development-Group/slice) | Rewrite of Soong, the Android build system, that writes Ninja build files. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/shramanb113/tfscan-blood/) | [tfscan-blood](https://github.com/shramanb113/tfscan-blood) | Scans AWS Terraform with 375 checks ported from checkov, and its capability list keeps it off the network. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/wes/bloodbank/) | [bloodbank](https://github.com/wes/bloodbank) | Indexes every public Blood package manifest on GitHub and serves a searchable site with capability badges and generated API docs. |

## Libraries and apps

| | Project | What it does |
| :-: | --- | --- |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/orhun/batatui/) | [batatui](https://github.com/orhun/batatui) | Terminal interfaces, rewritten from Ratatui. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/anomalyco/blood-web/) | [blood-web](https://github.com/anomalyco/blood-web) | Official web framework. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/tunnckoCoreHQ/hyper-blood/) | [hyper-blood](https://github.com/tunnckoCoreHQ/hyper-blood) | Web framework that also generates OpenAPI, an MCP server and typed clients. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/rvcas/spatter/) | [spatter](https://github.com/rvcas/spatter) | Typed SQL query builder. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/infinitytmbots/mongo.blood/) | [mongo.blood](https://github.com/infinitytmbots/mongo.blood) | MongoDB client. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/ohernandezdev/pdfblood/) | [pdfblood](https://github.com/ohernandezdev/pdfblood) | Reads, edits and fills PDFs, with Markdown and table output. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/ilyasakin/bloodpdf/) | [bloodpdf](https://github.com/ilyasakin/bloodpdf) | Turns HTML and CSS into PDF. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/arxhr007/blood-bank/) | [blood-bank](https://github.com/arxhr007/blood-bank) | More than 200 command-line tools for Linux and Windows. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/minpeter/batuin/) | [batuin](https://github.com/minpeter/batuin) | Shell history search compatible with Atuin. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/isturiz/zoxblood/) | [zoxblood](https://github.com/isturiz/zoxblood) | Port of zoxide, the `cd` command that learns your folders. Shares zoxide's database. |
| [➖](https://conorbronsdon.github.io/awesome-blood/projects/anomalyco/switchblade/) | [switchblade](https://github.com/anomalyco/switchblade) | Keyboard launcher for macOS, Windows and Linux from the makers of Blood. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/kaumnen/uq/) | [uq](https://github.com/kaumnen/uq) | Queries, edits and converts YAML, JSON, XML, TOML and more from the command line. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/thevilledev/BloodMagick/) | [BloodMagick](https://github.com/thevilledev/BloodMagick) | Runs everyday ImageMagick commands, or embeds in other programs as a C library. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/luisfelipeluis49/blood-pdf/) | [blood-pdf](https://github.com/luisfelipeluis49/blood-pdf) | Turns HTML and CSS into PDF without a browser, as WebAssembly for servers and web pages. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/Joseluk/bbox3d/) | [bbox3d](https://github.com/Joseluk/bbox3d) | Physics engine for 3D games, reworked from Box3D without calling C code. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/y0u-0/blood-supercluster/) | [blood-supercluster](https://github.com/y0u-0/blood-supercluster) | Groups nearby points on a map into clusters, as a Blood version of Supercluster. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/sauryagur/bloodtop/) | [bloodtop](https://github.com/sauryagur/bloodtop) | Terminal monitor for Linux with processor, memory, disk and network use and a process tree. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/saboorsarem/Blood-Office/) | [Blood-Office](https://github.com/saboorsarem/Blood-Office) | Desktop office suite with a word processor, spreadsheet and slides. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/tuancookiez-hub/bone-native/) | [bone-native](https://github.com/tuancookiez-hub/bone-native) | Builds iPhone and Android apps with the phone's own views. Early work. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/atresnjo/vein/) | [vein](https://github.com/atresnjo/vein) | Builds iPhone and Mac apps with native UIKit and AppKit views. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/Ennyw/bloodrawr/) | [bloodrawr](https://github.com/Ennyw/bloodrawr) | Archive manager for Windows and Linux that opens RAR, 7z, ZIP and TAR. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/gl00mt1t4n/bloodspark/) | [bloodspark](https://github.com/gl00mt1t4n/bloodspark) | Tensor, autograd and neural network library. Work in progress. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/matthewp/artery/) | [artery](https://github.com/matthewp/artery) | Framework for writing Cloudflare Workers, with templates checked when you compile. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/rishabhx29/serumui/) | [serumui](https://github.com/rishabhx29/serumui) | Copy-and-paste components for Blood's native UI package. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/jamesward/blood-html/) | [blood-html](https://github.com/jamesward/blood-html) | Reads and writes HTML, and checks templates when you compile. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/dl-alexandre/bloom/) | [bloom](https://github.com/dl-alexandre/bloom) | Actor runtime modeled on the one under Erlang and Elixir. Not yet a replacement for it. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/Psycarlo/hematite/) | [hematite](https://github.com/Psycarlo/hematite) | Bitcoin index server for wallets and explorers, with the Esplora and Electrum protocols. Experimental. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/stolinski/blsd/) | [blsd](https://github.com/stolinski/blsd) | Lists files in the terminal with colors and icons, like lsd. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/mortezaom/bloodfetch/) | [bloodfetch](https://github.com/mortezaom/bloodfetch) | Shows your system's details in the terminal, on Windows, macOS and Linux. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/consolelabs/hemorrhage/) | [hemorrhage](https://github.com/consolelabs/hemorrhage) | Disk cleaner for the Mac terminal that asks before it deletes anything. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/desboisGIT/hematite/) | [hematite](https://github.com/desboisGIT/hematite) | Library for f64 arrays on the CPU, with borrowed views, broadcasting, reductions and matrix products. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/codepawl/marrow/) | [marrow](https://github.com/codepawl/marrow) | Trains and runs models on the CPU, CUDA and Apple Metal. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/fcaravaca/hemocharts/) | [hemocharts](https://github.com/fcaravaca/hemocharts) | Library for drawing statistical charts. Still changing before its first stable version. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/fahmiirsyadk/devour/) | [devour](https://github.com/fahmiirsyadk/devour) | Monitoring server for Linux and macOS that collects telemetry and checks uptime, stored in SQLite. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/maria-rcks/bernel/) | [bernel](https://github.com/maria-rcks/bernel) | Kernel that boots in a virtual machine and runs Linux programs. Early work. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/jackoregankenny/mitosis/) | [mitosis](https://github.com/jackoregankenny/mitosis) | Runs and forks small Linux virtual machines. Unaudited, so not for untrusted code. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/obselate/vkblood/) | [vkblood](https://github.com/obselate/vkblood) | Vulkan loader for Linux, with a Blood wrapper. Covers part of the API. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/tuancookiez-hub/blood-bar/) | [blood-bar](https://github.com/tuancookiez-hub/blood-bar) | Taskbar for Windows 11 made of liquid blood, or clear glass if you prefer. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/nexxeln/btorrent/) | [btorrent](https://github.com/nexxeln/btorrent) | BitTorrent library modeled on libtorrent, with C and Python interfaces. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/afomera/fullbleed/) | [fullbleed](https://github.com/afomera/fullbleed) | Markdown editor and viewer for macOS and Linux. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/amragaey/blust/) | [blust](https://github.com/amragaey/blust) | Small web framework for HTTP and JSON APIs, with add-ons for auth, sessions and TLS. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/sdairs/bloodhouse/) | [bloodhouse](https://github.com/sdairs/bloodhouse) | Experiment in having agents port the ClickHouse database. Not for production. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/SnaetWarre/Pulse/) | [Pulse](https://github.com/SnaetWarre/Pulse) | Small in-memory data store that speaks the Redis protocol. Not for data you can't lose. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/infinitytmbots/discord.blood/) | [discord.blood](https://github.com/infinitytmbots/discord.blood) | Library for writing Discord bots, where each command is a struct. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/culpritsql/blood-mssql/) | [blood-mssql](https://github.com/culpritsql/blood-mssql) | SQL Server driver with streaming queries, stored procedures and bulk copy over TDS 8.0. |
| [🔧](https://conorbronsdon.github.io/awesome-blood/projects/0mar089/Bloodycord/) | [Bloodycord](https://github.com/0mar089/Bloodycord) | Unofficial Discord client with messages and profiles. Discord may close accounts that use one. |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/sogik/blodo/) | [blodo](https://github.com/sogik/blodo) | File explorer written in Blood. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/AKSAATHWIK/heart-in-blood/) | [heart-in-blood](https://github.com/AKSAATHWIK/heart-in-blood) | Beating heart made of blood cells in the browser, with a pulse that rises when you click it. |

## Learning

| | Project | What it does |
| :-: | --- | --- |
| [🕰️](https://conorbronsdon.github.io/awesome-blood/projects/quiet-ghost/learn-blood/) | [learn-blood](https://github.com/quiet-ghost/learn-blood) | Learn Blood by fixing 114 small broken programs, in the style of Rustlings. |
| [✅](https://conorbronsdon.github.io/awesome-blood/projects/vixhal-baraiya/microgpt-blood/) | [microgpt-blood](https://github.com/vixhal-baraiya/microgpt-blood) | A tiny GPT, trained and run with no dependencies. Short enough to read. |

<!-- projects:end -->

## Check it yourself

With `blood` on your PATH:

```sh
scripts/check.sh orhun/batatui
```

Leave out the name to check every project. This downloads and compiles other people's code, so use a container.

## Add a project

Open a pull request or an issue. See [CONTRIBUTING.md](CONTRIBUTING.md). If your project's mark is out of date, say so and we'll run it again.

## About

Maintained by [Conor Bronsdon](https://conorbronsdon.com/), host of [Chain of Thought](https://chainofthought.show/). This list is independent and not affiliated with Anomaly, the makers of Blood.

The list is dedicated to the public domain under [CC0 1.0](LICENSE). Each project has its own license.
