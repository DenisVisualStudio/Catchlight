# Catchlight

**A free, open-source photo studio for Blender.** Real strobes, real modifiers, an accurate flash meter and a camera that exposes like a camera. Plan the lighting before you rent the room.

[Website](https://catchlight.denisvisualstudio.com) · [Download](https://github.com/DenisVisualStudio/Catchlight/releases/latest) · [简体中文](README.zh-CN.md)

![A Parisian salon studio with three strobes, rendered with Catchlight](docs/images/studio.jpg)

## What it does

- **Lights** — 27 heads from Godox, Profoto, Aputure, Nanlite and ARRI, modelled from their real guide numbers. Power in stops, colour temperature, modelling of high-speed sync.
- **Modifiers** — 64 softboxes, strips, octas, parabolics, umbrellas, beauty dishes, snoots, fresnels and projection spots with gobos.
- **Light shapers** — 48 flags, nets, foam boards, V-flats, reflectors, butterfly frames and diffusion frames.
- **Calibrated diffusion** — 18 materials (LEE 216 / 250 / 251 / 252 / 410 / 129, grid cloth, silk, muslin, nets, glass, opal acrylic). Rendered transmission matches the manufacturer's figure within 0.1 stop.
- **Flash meter** — incident reading at the subject for every light, including the loss through any diffusion in between. Type an aperture and the power is solved for you.
- **Camera** — shutter, aperture, ISO and white balance in 1/3 stops, aspect ratios, depth of field, autofocus on the subject, histogram, false colour, composition guides.
- **Capture bar and render queue** — press the shutter and the frame renders in a background process while you keep lighting. Every shot stores its full setup so you can restore it later.
- **Rooms** — 12 studio rooms with real windows, skylights, wall mouldings and an infinity cove. Ceiling height from 2.6 to 12 m. Sun position by city, date and time.
- **Viewport handles** — drag a light around the subject, raise it, tilt it, change power, all from the 3D view.
- **Set dressing** — props drop onto the surface below, handles sit at each product's centre, room walls can be dragged and the ceiling stays hidden. Move a device and its cables re-route themselves; one click adds a power strip under the desk with a single cable to the wall.
- **Lighting diagram** — export a top-down plan with camera settings and gear list as a PDF.
- **Eight languages** — English, 简体中文, 繁體中文, 日本語, 한국어, Deutsch, Français, Español.

![Bare flash, through silk, through full grid cloth](docs/images/diffusion.jpg)

![The capture bar inside Blender](docs/images/capture-bar.jpg)

## Install

Requires Blender 4.5 or newer on macOS, Apple Silicon or Intel (developed on Blender 5.3, Cycles).

1. Download the latest `.zip` from [Releases](https://github.com/DenisVisualStudio/Catchlight/releases/latest).
2. In Blender open **Edit › Preferences › Get Extensions**, click the arrow in the top-right corner and choose **Install from Disk…**, then pick the zip.
3. In the 3D viewport press **N**, open the **Catchlight** tab and click **Demo Studio**.

To build the zip yourself:

```bash
blender --command extension build --source-dir photo_studio
```

## Models and textures are not included

This repository contains only the add-on code, its own icons and a CC0 base mannequin.

- **People** — bring your own. Any `.blend`, `.fbx`, `.obj`, `.glb` or `.usdz` works. Scanned humans from RenderPeople, 3D Scan Store, Ten24 and similar libraries have their own licences and must be downloaded from their sites.
- **Room textures** — the rooms use CC0 PBR textures from [ambientCG](https://ambientcg.com). They are not bundled.

See [THIRD_PARTY.md](THIRD_PARTY.md).

## Develop

```bash
blender -b --factory-startup -P tests/all.py        # full self-test
blender -b --factory-startup -P tests/exposure.py   # grey-card exposure check
blender -b --factory-startup -P tests/diffusion.py  # diffusion transmission against manufacturer data
```

All gear lives in `photo_studio/data.py`. Add a light or a modifier there, then run `tools/生成缩略图.py` to render its icon.

## Licence

[GPL-3.0-or-later](LICENSE).

Godox, Profoto, Aputure, Nanlite, ARRI and LEE Filters are trademarks of their respective owners. Catchlight is an independent project and is not affiliated with or endorsed by any of them. The light and modifier models are original geometry built from published specifications.
