# AFTER HOURS — Porsche 930 driving film

A standalone real-time Three.js animation. No accounts, asset CDNs or API keys needed at runtime. Existing projects in the repository are unchanged.

## Run

From the repository root:

```sh
npm ci
npm run porsche
```

Open the preview on port 5180. Production build: `npm run porsche:build` (outputs `dist/porsche-drive`). Serve that output as a standalone site root.

## Controls

- 01 Tracking, 02 Chase, 03 Profile, 04 Director (cycles through shots every nine seconds).
- Space: play/pause. Keys 1–4: camera selection.
- Four paint finishes; optional **synthesized** engine/road sound.
- Record: save a 20-second, 30 fps-target WebM of the canvas. The interface and audio are intentionally excluded. Browser performance determines actual frame rate. Record requires MediaRecorder/captureStream support. No prerecorded video is included.
- Fullscreen (when allowed by the embedding browser).
- Reduced-motion preference starts the animation paused.

## Assets and permissions

### Porsche

**FREE 1975 Porsche 911 (930) Turbo** by **Lionsharp Studios**.

Original: https://sketchfab.com/3d-models/free-1975-porsche-911-930-turbo-8568d9d14a994b9cae59499f0dbed21e

Author: https://sketchfab.com/lionsharp

License: **Creative Commons Attribution 4.0 International (CC BY 4.0)**: https://creativecommons.org/licenses/by/4.0/

Downloaded from the publicly available mirror at https://github.com/BigSmoke4/3D-Porsche-911/blob/main/free_1975_porsche_911_930_turbo.glb. The GLB's embedded asset metadata explicitly names the original author, source, title and license; it remains in the optimized GLB.

Changes: meshopt compression, deduplication, welding/simplification, textures resized to at most 1024px, runtime repainting, replacement glass/paint materials, hidden baked shadow/coat, and reparented wheel meshes to animated axle pivots. The original ~74 MB download was reduced to ~17 MB. Four rims/tires retained as distinct parts. Keep the above attribution and indicate modifications when redistributing the model or sharing films based on it. No endorsement is implied. Trademark/design rights are separate from the model's copyright license.

Optimization command (requires an original input file):

```sh
npx @gltf-transform/cli optimize original.glb public/models/porsche-930-web.glb --compress meshopt --texture-size 1024 --join false --flatten false --instance false --palette false
```

### Lighting environment

**Venice Sunset** by **Greg Zaal / Poly Haven**. **CC0 1.0**.

Original and license: https://polyhaven.com/a/venice_sunset

1K HDR mirror: https://github.com/mrdoob/three.js/blob/dev/examples/textures/equirectangular/venice_sunset_1k.hdr

The HDR is used for reflections and ambient illumination, not as a ready-made city model. Architecture, storefronts/signs, foliage, pavement, road texture, sky and lighting layout are custom procedural geometry/textures in `main.js`. No third-party environment geometry is represented as downloaded.

### Libraries

Three.js (MIT), Vite (MIT); installed through the existing repository dependency manifest. This is an independent artistic study, not an official Porsche promotion.

## Verification

`npm run porsche:build` compiles the standalone project. `node porsche-drive/test/assets.mjs` checks the GLB integrity, author/license, wheel meshes, and HDR header. Optional `test/browser.mjs` uses playwright-core + @sparticuz/chromium (install locally with `npm install --no-save --package-lock=false playwright-core @sparticuz/chromium`). Linux browser system libraries must be available. It exercises loading, camera selection, paint, pause, credits and mobile layout, and saves ignored QA screenshots. GPU rendering is recommended; software rasterization is slow.

## Generic GLB viewer download

`downloads/porsche-911-compatible.glb` is a separate, uncompressed, self-contained
car-only export for generic glTF 2.0 viewers. It has float geometry, embedded PNG
textures and core metallic/roughness materials, with no required extensions.
It uses the film's oxblood paint color, removes the redundant outer coat and baked
shadow plane, and retains original author/license/source metadata. The driving
animation and procedural city are **not** in this file. Geometry compression,
material extensions and nonstandard image formats were removed to improve
compatibility. Validated with Khronos glTF Validator: zero errors and warnings.
Use `scripts/make-compatible.mjs` to regenerate (optional dependencies listed in
that script). Download the file locally and drag it into your chosen viewer;
a GitHub `blob` page URL is an HTML page, not a model URL.
