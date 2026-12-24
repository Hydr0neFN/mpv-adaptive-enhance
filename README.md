**English** · [繁體中文](README.zh-TW.md)

# mpv-adaptive-enhance

My panel went from 1080p144 to 1440p180, and the shader chain that had been free started dropping 52 frames a second on 1080p180 files. A 180 fps library was playing at about 60. Cost scales with pixels times frame rate, so no fixed rule was right.

This is an [mpv](https://mpv.io) setup for Windows that works it out **per video, while it plays**: which upscaling or sharpening shaders, how much motion interpolation, and for streams which YouTube resolution the connection can actually feed.

![GPU time per frame: no shader 0.84 ms, KrigBilateral with CAS 1.3 ms, ravu 1.8 ms, ArtCNN C4F16 4.5 ms, the old C4F32 default 10.9 ms, against a 5.56 ms refresh at 180 Hz](docs/img/shader-cost.png)

## How it picks

For each file it builds a ladder, heaviest first:

`RIFE → MVTools "flow" → MVTools "block" → full shaders → light → chroma only → nothing`

The interpolation rungs aim at your refresh rate divided by 1, 2, 3 or 6. They carry only chroma reconstruction, because I want frame rate before image quality.

```mermaid
flowchart TD
    O["open a video"] --> S["start at the highest rung<br/>not known to fail"]
    S --> P["play, check every 2 s"]
    P -->|"2 bad checks in a row"| D["step down one rung,<br/>remember for 14 days"]
    D --> P
    P -->|"30 s clean"| H["remember this rung held"]
    H -->|"held for 3 files"| U["next file tries<br/>one rung higher"]
```

A check is bad when frames are dropped, delayed or mistimed, playback runs under 92% speed, the interpolator delivers under 90% of its target, or the GPU time no longer fits the refresh. Pauses, seeks, cache stalls and window resizing are not counted.

Limits are remembered for the exact source and display, and also per class (resolution and frame-rate bucket), so a new file of a familiar kind starts in the right place. `Ctrl+Shift+r` forgets them.

### Shaders on the "full" and "light" rungs

| Render scale | Full | Light |
|---|---|---|
| upscale ≥ 1.6x | CfL + ArtCNN C4F16 | CfL Lite + CAS-scaled |
| upscale 1.3–1.6x | CfL + ravu-zoom-ar-r3 | CfL Lite + CAS-scaled |
| 1:1 | CfL + CAS | CfL Lite + CAS |
| downscale | KrigBilateral + adaptive-sharpen | none |

CfL is chroma-from-luma prediction. This is the automatic choice; `Alt+a` (anime / 3D), `Alt+l` (live action) and `Alt+g` (grainy) change the full chain.

### Interpolation

Two kinds. **MVTools** is block matching on the CPU and cheap. **RIFE** is a neural net on the GPU through Vulkan, better and much heavier. Both are on `auto`: RIFE is tried first and dropped when it cannot keep up. Expect a hitch while it spins up; if that bothers you, `Ctrl+r` cycles it off, or set `adaptive_enhance-rife=off`.

![MVTools on a Ryzen 7 7700: block matching to 90 fps is full speed for 1080p and 4K; to 180 fps only for 1080p; flow to 180 never](docs/img/interpolation.png)

### Streams

`ytdl-adaptive.lua` exists because of one evening: with downloads sharing the line, a 17 Mbps 4K stream arrived at about 4.6 Mbps and mpv sat buffering every few seconds. It looked like YouTube was broken. Now it starts at the last height that played cleanly (within 30 minutes, else 2160), reloads one step lower at the same position when playback stalls, and tries one step higher after a minute with a full cache. If a stream fails to open it retries other YouTube player clients.

## Requirements

- Windows 10/11, 64-bit, with `winget` (if the command is missing, install "App Installer" from the Microsoft Store)
- a GPU with a current Vulkan driver
- internet during install and about 300 MB of disk
- no administrator account; Windows may show one permission prompt while mpv installs

**Tested on one machine:** RX 9070 XT, Ryzen 7 7700, 2560x1440 at 180 Hz. The ladder is meant to adapt to slower hardware, but NVIDIA, Intel and other panels have not been tried, and the first minutes there may stutter while it learns. Reports welcome.

## Install

1. Download this repository (**Code → Download ZIP**) and unzip it.
2. Right-click an empty spot in the folder, **Open in Terminal**, run:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\install.ps1
   ```

3. Sign out of Windows and back in once, so mpv sees the new PATH.

The installer:

- installs mpv (shinchiro build), yt-dlp, Deno and Python 3.13 with `winget`, skipping what you have
- installs VapourSynth with `pip` and registers it for mpv
- downloads MVTools, RIFE and the shaders
- writes `mpv.conf`, `input.conf`, the scripts and `.vpy` files to `%APPDATA%\mpv` (your old `.conf` files go to `backup-<date>\` first)
- configures [mpv.net](https://github.com/mpvnet-player/mpv.net) too if present, with RIFE off there
- creates a **Play in mpv** desktop shortcut

Options: `-SkipRife`, `-NoShortcut`, `-MvtoolsDll <path>`. Re-running updates in place.

## Use

Open local files with mpv as usual. For YouTube and other sites, copy the link and double-click **Play in mpv** (files dropped on it work too). A new kind of video may hitch once or twice in the first 15–40 seconds while it is being measured.

| Key | Action |
|---|---|
| `Tab` | Menu: video type, level, interpolation, RIFE, stream quality |
| `` ` `` | Live stats: current rung, drops, render time |
| `Ctrl+i` / `Ctrl+Shift+i` | One-line status / active shaders |
| `Alt+a` / `Alt+l` / `Alt+g` / `Alt+u` | Anime / live action / grainy / back to auto |
| `Ctrl+r` | RIFE: off → auto → on |
| `Ctrl+s` | All enhancement off and on, for A/B |
| `Ctrl+Shift+r` | Forget the learned limit |
| `Ctrl+1` / `Ctrl+2` | Stream up to 4K / at most 1080p30, so RIFE has room |
| `Alt+0` … `Alt+6` | Manual shader presets (until `Alt+u`) |
| `Ctrl+d` / `Ctrl+p` | Deband / mpv's stats page |

### Options

In `%APPDATA%\mpv\mpv.conf`, for example `script-opts-append=adaptive_enhance-mv=off`.

| Option | Values | Default |
|---|---|---|
| `adaptive_enhance-mv` | `auto`, `off` | `auto` |
| `adaptive_enhance-rife` | `off`, `auto`, `on` (`on` ignores the learned RIFE budget) | `auto` |
| `adaptive_enhance-content` | `auto`, `anime`, `live`, `grainy` | `auto` |
| `adaptive_enhance-resync_seek` | `yes`: a zero-length seek 1.5 s after each rung change, for a device player that resyncs only on seek | `no` |
| `adaptive_enhance-skip_top` | never use the N heaviest rungs (the last one stays) | `0` |
| `ytdl_adaptive-reload` | `no`: never change resolution mid-playback | `yes` |
| `ytdl_adaptive-fallback_clients` | YouTube clients joined with `+` | `web_embedded+tv+mweb` |

## How good are the shaders?

PSNR in dB of one paused frame against a 1440p reference downscaled from a 4K master, for 3D render / 2D anime / live action:

| Chain | 1080p→1440p | 720p→1440p |
|---|---|---|
| CfL + ArtCNN C4F16 | 32.79 / 45.63 / 46.49 | 32.31 / 42.27 / 43.85 |
| CfL + ravu-zoom-ar-r3 | 32.71 / 46.86 / 46.64 | 32.06 / 42.07 / 44.13 |
| KrigBilateral + CAS-scaled | 32.69 / 45.21 / 46.10 | 31.79 / 39.13 / 43.59 |

Read with care: one frame per content type, a Lanczos-downscaled reference (which favours soft scalers and punishes sharpening), and 0.1–0.3 dB is noise. Only the large gaps are solid: FSR and NIS scored 3–8 dB lower on the 2D anime frame (0.1–2.5 dB on the other two) and were dropped, and ArtCNN C4F32 cost more than twice C4F16 for the same quality. A proper comparison would use many frames, a lossless source and SSIMULACRA2 or VMAF.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| mpv closes about 3 s after opening a video, no error | VapourSynth is not on PATH yet. Sign out and in; then re-run the installer. |
| mpv.net freezes at "vapoursynth initializing" | The RIFE plugin hangs inside mpv.net. Use `mpv.exe` (the shortcut does) if you want RIFE. |
| mpv driven by another app (funscript or device player) drifts out of sync | For that instance only, add `script-opts-append=adaptive_enhance-mv=off`, `…adaptive_enhance-rife=off` and `…adaptive_enhance-resync_seek=yes` to its `mpv.conf`. Shaders do not affect timing. |
| YouTube: HTTP 403 or "no video formats" | yt-dlp is out of date: `winget upgrade yt-dlp.yt-dlp`. |
| Stutter for the first seconds of a file | The ladder is still settling. |
| Picture looks no different | Press `` ` ``. At 1:1 on a sharp source there is little to improve; compare with `Ctrl+s`. |
| "could not download mvtools.dll" | No internet or a proxy. Retry, or build it in [`third_party/mvtools`](third_party/mvtools) and pass `-MvtoolsDll <path>`. |
| Is VapourSynth set up? | `py -3.13 -m vapoursynth check-env` should say "this installation" on every line; `py -3.13 -c "import vapoursynth as vs; print(vs.core.mv, vs.core.rife)"` should print two plugins. |
| Want the old config back | `%APPDATA%\mpv\backup-<date>\` |
| Screen goes black for a few seconds (GPU driver reset) | Seen once, with an AV1 1080p180 file, not reproduced in 5 retries. If it recurs set `hwdec=d3d11va-copy`. Plain `d3d11va` does not work with `gpu-api=vulkan`: mpv silently decodes in software. |

## Uninstall

Delete:

- `%APPDATA%\mpv\mpv.conf`, `input.conf` and the folders `scripts-adaptive`, `vs`, `shaders` (then restore from `backup-<date>\`)
- the same two `.conf` files in `%APPDATA%\mpv.net\`, if you have mpv.net
- `%LOCALAPPDATA%\mpv-adaptive-enhance` and the desktop shortcut
- learned data: `%APPDATA%\mpv\adaptive-cache.json` and `ytdl-adaptive.json`

Programs: `winget uninstall shinchiro.mpv` (likewise `yt-dlp.yt-dlp`, `DenoLand.Deno` and Python if unused) and `py -3.13 -m pip uninstall vapoursynth`. The installer may also have added the Python and VapourSynth folders to your user PATH.

## Licences

This repository's own files are [MIT](LICENSE), except the two MVTools patches in [`third_party/mvtools`](third_party/mvtools), which are under GPL-2.0 like MVTools. The components below are not part of the source tree; the installer downloads them.

| Component | Author | Licence |
|---|---|---|
| [mpv](https://mpv.io) (shinchiro build) | mpv developers | GPL-2.0+ / LGPL-2.1+ |
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | yt-dlp contributors | Unlicense |
| [VapourSynth](https://github.com/vapoursynth/vapoursynth) | Fredrik Mellbin | LGPL-2.1 |
| [vapoursynth-mvtools](https://github.com/dubhater/vapoursynth-mvtools) v29_2 (and the two patches to it in [`third_party/mvtools`](third_party/mvtools)) | dubhater et al. | GPL-2.0 |
| [VapourSynth-RIFE-ncnn-Vulkan](https://github.com/styler00dollar/VapourSynth-RIFE-ncnn-Vulkan) r9_mod_v33 + rife-v4.6 model | HolyWu, styler00dollar; RIFE by hzwer | MIT |
| [KrigBilateral](https://gist.github.com/igv/a015fc885d5c22e6891820ad89555637) | igv | LGPL-3.0 |
| [adaptive-sharpen](https://gist.github.com/igv/8a77e4eb8276753b54bb94c1c50c317e) | bacondither (port: igv) | BSD-2-Clause |
| [CAS / CAS-scaled](https://gist.github.com/agyild/bbb4e58298b2f86aa24da3032a0d2ee6) | AMD (port: agyild) | MIT |
| [CfL_Prediction](https://github.com/Artoriuz/glsl-chroma-from-luma-prediction) | Artoriuz | MIT |
| [ArtCNN](https://github.com/Artoriuz/ArtCNN) | Artoriuz, Kacper Michajłow | MIT |
| [ravu-zoom-ar-r3](https://github.com/bjin/mpv-prescalers) | bjin | LGPL-3.0 |

**mvtools.dll** is attached to this repository's releases, built by [GitHub Actions](.github/workflows/mvtools.yml) from upstream v29_2 plus two build-only patches in [`third_party/mvtools`](third_party/mvtools) (static linking and one mingw compile error), so it is GPL-2.0 like upstream. Upstream's last GitHub release with a Windows download is v24, which current VapourSynth refuses to load. PyPI has newer Windows wheels of `vapoursynth-mvtools`; this installer does not use them and I have not tried them.

SVP's svpflow libraries are not used: on Windows they need the SVP Manager, which is paid.
