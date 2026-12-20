# FudanCampus · Handan Campus in 3D

[中文](README.md) · **English**　|　[Explore the campus](https://bennix.github.io/FudanCampus/?lang=en) · [Map](https://bennix.github.io/FudanCampus/?map&lang=en) · [Seven-stop tour](https://bennix.github.io/FudanCampus/cinematic/?lang=en) · [Making the film](https://bennix.github.io/FudanCampus/making-of/?lang=en)

**[▶ Watch Paper Fudan II · Between Sun and Moon](https://bennix.github.io/FudanCampus/?film&lang=en)**　·　01:08　·　35 MB

[![Play the film · A red paper plane enters Yan Garden](web/making-of/stills/yan-gate.webp)](https://bennix.github.io/FudanCampus/?film&lang=en)

[Enter Yan Garden](https://bennix.github.io/FudanCampus/?view=yanyuan-gate&lang=en) · [Center for Japanese Studies](https://bennix.github.io/FudanCampus/?view=japan&lang=en) · [Bridge and lotus pond](https://bennix.github.io/FudanCampus/?view=yanyuan-bridge&lang=en)

Follow the red plane from the plaza past the old gate and through the hexagonal doorway. The Center for Japanese Studies appears behind the bamboo before the camera turns to the pond. The tour now shares the film’s gate, arched bridge, Taihu rocks, lotuses and south façade.

FudanCampus reconstructs the Handan campus of Fudan University in Shanghai. It combines a virtual walk, a map, an orbit camera and a real-time tour. The models cover the main grounds and the east, north and south areas. This is a community reconstruction. Building names span different map editions. Heights, landscaping, entrances and footpaths may differ from the campus today. Use the map to explore the model. It is unsuitable for real-world navigation or surveying.

<details>
<summary>Yan Garden models and walking collisions</summary>

Run these commands in web/ to rebuild the three levels of detail and the walking mesh from the compressed geometry. The Pages build uses the checked-in GLBs.

```sh
node build-fudan-world.mjs --garden-only
node build-walk-collision.mjs
npm run test:lod && npm run test:walk
```

To extract the geometry again from the local film project, run these commands first. The offline scene and temporary meshes stay out of the web distribution.

```sh
blender -b --factory-startup --disable-autoexec film.blend --python-exit-code 1 -P ../scripts/export_yan_garden.py -- /tmp/yan-export
node pack-yan-garden.mjs /tmp/yan-export/film-meshes.bin
```

</details>

## Choose a way to visit

| Experience | What to do |
| --- | --- |
| [Live tour](https://bennix.github.io/FudanCampus/cinematic/?lang=en) | Travel through Guanghua, cherry blossoms, the gate, Xi Garden, Teaching Building 3, the Science Library and the campus panorama. Drag to take control, use the dots to change stops or switch to walking. |
| [Outdoor walk](https://bennix.github.io/FudanCampus/?walk&lang=en) | Use WASD or the arrow keys, drag to look around, Shift to walk faster and Space to jump. Esc leaves walking mode. Use the on-screen controls on touch devices. Building interiors are closed. |
| [Aerial view](https://bennix.github.io/FudanCampus/?view=overview&lang=en) | Drag to orbit, pinch or scroll to zoom. Select a floating label or a saved viewpoint. Set labels to automatic, full or off. |
| [Campus map](https://bennix.github.io/FudanCampus/?map&lang=en) | Press M, pan and zoom, choose a category, then select a point or a building. The location arrow represents the virtual camera. Green marks visited places. Visits stay in this browser. |
| [VR simulation](https://bennix.github.io/FudanCampus/?vr=stereo&landmark=27&perf=1&lang=en) | Switch between mono and stereo. Aim with T or the right mouse button. Native immersive WebXR needs a compatible headset and a secure context. |

### Landmarks worth a closer look

- The [Main Gate](https://bennix.github.io/FudanCampus/?view=gate&lang=en) faces Handan Road. Both barrier arms respond to an approaching walker. The [Old Gate](https://bennix.github.io/FudanCampus/?view=oldgate-seal&lang=en) has a crest split across two doors.
- Visit the [wooden bridge in Yan Garden](https://bennix.github.io/FudanCampus/?view=yanyuan-bridge&lang=en), the [Centennial Bell](https://bennix.github.io/FudanCampus/?view=yanyuan-bell&lang=en), [Xi Garden](https://bennix.github.io/FudanCampus/?view=xiyuan&lang=en) and [Yizhu Hall](https://bennix.github.io/FudanCampus/?view=yizhu&lang=en), the former history museum.
- Try the [rotating sphere at Teaching Building 3](https://bennix.github.io/FudanCampus/?view=teaching3-sphere&lang=en). Drag the shell sideways to see the copper-colored beads inside. Compare the [book sculpture at Building 4](https://bennix.github.io/FudanCampus/?view=teaching4-books&lang=en) with the [stairs at Building 5](https://bennix.github.io/FudanCampus/?view=teaching5-stairs&lang=en).
- Inspect the [Science Library entrance](https://bennix.github.io/FudanCampus/?view=library-entry&lang=en). The stairs and ramps lead to a shared landing. See the [skywalk at Ye Yaozhen Student Center](https://bennix.github.io/FudanCampus/?view=yeyaozhen-rear&lang=en), [North Campus Gymnasium](https://bennix.github.io/FudanCampus/?view=gym&lang=en) and [Tu Haiming Library](https://bennix.github.io/FudanCampus/?view=tu-library&lang=en).

## Between Sun and Moon

The [production journal](https://bennix.github.io/FudanCampus/making-of/?lang=en) follows the red paper plane from a printed map to a 67.833-second film. It includes frames from the final edit, links to matching interactive views, a draggable planting comparison and a shot-by-shot record of the final render pass.

We used the campus layouts and models as a starting point for a separate Blender 5.1 Cycles scene. We worked on brick, rough wood, glass and brass, rebuilt planting around the camera paths and timed the cameras to the score. Google Colab rendered 459 revised frames on T4 and L4 GPUs. The remaining 1,169 frames came from the previous ungraded sequence. We verified the 16-bit PNG files, graded the edit, added titles and sound and checked the QR code after encoding. The live browser tour has its own camera paths, materials and detail budget. The site includes the full film in a compact web edition and selected stills. The master, standalone soundtrack and offline Blender files are stored separately.

## Run the web project

Install Git, Node.js 22.13 or later and npm. Python 3 is also required for the Pages validation scripts. Use a full checkout so model validation can read the accepted assets and field reviews. The repository contains large binary files.

```sh
git clone --depth=1 https://github.com/bennix/FudanCampus.git
cd FudanCampus/web
npm ci
npx vite --config vite.local.config.ts --host 127.0.0.1 --port 5173
```

Open [the local site](http://127.0.0.1:5173/?lang=en). On macOS, the repository launcher `启动校园.command` also starts the local Vite server. The real-time viewer uses WebGL 2. A local HTTP server is needed for model and texture requests.

To test and build the production site, run these commands in `web/`.

```sh
npm run test:language
npm run test:lod
npm run test:walk
npm run test:claimed
npx tsc --noEmit -p tsconfig.campus.json
npm run build:pages
```

The Pages build validates models, LOD assets and walking data before it bundles the site into `web/dist-pages/`. It uses the base path `/FudanCampus/`. Serve the output from that subdirectory for production testing. A push to `main` triggers [the Pages workflow](.github/workflows/pages.yml). The web application can run from the supplied GLBs without Blender.

## How the project fits together

| Path | Purpose |
| --- | --- |
| `web/app/page.tsx` and `web/app/campus-scene.tsx` | Lightweight entry page, then a lazy-loaded Three.js scene with cameras, labels, map, walking and VR. |
| `web/app/CampusMap.tsx` and `web/public/buildings.json` | Places, label anchors, filters, visit history and interactive map. Source IDs disambiguate repeated map numbers. |
| `web/lib/locale.ts`, `copy.ts`, `places.ts` | Language selection, interface text and English names for map locations and camera stops. |
| `web/cinematic/` and `web/making-of/` | Real-time camera tour and illustrated production journal. These are separate Pages entries. |
| `web/public/campus-plan.json` | Footprints, paths, landscaping and lamps, derived from the campus map datasets. |
| `web/lib/campus-lod.ts`, `lod-policy.ts`, `web/public/campus-lod.json` | Load low-detail assets first, prioritize nearby objects, then refine the visible scene. Vegetation tiles share compressed bundles on Pages. |
| `web/lib/campus-walk.ts`, `web/app/CampusXR.ts`, `web/lib/campus-xr.ts` | Outdoor collision checks, WebXR headset input and browser simulation. |
| `assets/`, `field-review/`, `references/`, `output/`, `scripts/` | Source assets, accepted reviews, visual evidence, exports and model tools. |

### Editing and translation

A valid `?lang=en` or `?lang=zh` takes precedence, followed by this browser’s saved preference. English-language browsers start in English, others in Chinese. The switch preserves view parameters. Map filters use the original Chinese place names internally. Translate at display time so that filtering, camera matching and visits remain stable. Inscriptions on doors, original maps and reference photographs keep their original text.

Add a new location to the source data, give it a stable ID, add its English display name in `web/lib/places.ts`, and check the label in the map and scene. Add interface text to `web/lib/copy.ts` or a paired `say(zh, en)` call. Test both languages on a narrow viewport. Keep the English credits and the Chinese source anchors in sync.

### Building models and levels of detail

Use the building ID as the unit of collaboration. Keep metric scale, site coordinates, textures and material names consistent. Check the ground contact, roofline and entrance from several directions before rebuilding the appropriate LOD and walking data. The accepted Hanbing Hall v14 files are recorded in `assets/protected-buildings.json`. The separate historical preview and source files retain their accepted checksums.

The following commands illustrate targeted rebuilding from the repository root. They write generated files. Work on a separate branch and inspect the resulting changes.

```sh
blender -b --python scripts/build_lods.py -- buildings-17
python3 scripts/validate_lods.py
node web/validate-teaching4.mjs
```

The [Chinese project record](README.md) contains building-specific regeneration sequences and the original field notes. For architectural evidence and methodology, see the [facade study](https://bennix.github.io/FudanCampus/elevation-research-report-en.html?lang=en) and [technical report](https://bennix.github.io/FudanCampus/technical-report-en.html?lang=en). Each English edition links to the original annotated research archive.

## Sources and licensing

See [Licensing](LICENSING.md), [GPL-3.0-only](LICENSE) and [model credits and downloads](https://bennix.github.io/FudanCampus/model-credits-en.html?lang=en). Original code by bennix, third-party models and the map databases have distinct terms. Map data © OpenStreetMap contributors, via Guo Haobo’s [Fudan World](https://github.com/realhansguo-ai/fudan-world), under ODbL 1.0. See the [production journal](https://bennix.github.io/FudanCampus/making-of/?lang=en#planting) for additional film assets.

## Official distribution territory and assumption of risk

**Worldwide distribution excluding the European Economic Area (EEA).** The maintainer offers this non-commercial community release outside the EEA. The maintainer distributes this release free of charge, does not display advertisements in it, and does not collect or monetize users’ personal data in connection with its distribution. The EEA comprises the Member States of the European Union, Iceland, Liechtenstein and Norway. The maintainer does not offer official installers, system images, pre-built binaries, binary updates or support to persons located in the EEA. If you are located in the EEA, please do not download these materials from the maintainer’s official distribution channels.

**Source code and future releases.** The license accompanying each version governs that version. For any future version expressly released under separate terms excluding the EEA, persons located in the EEA must not download, clone or compile the covered source code to the extent provided by those terms and permitted by applicable law. This notice preserves rights already granted, including rights under applicable open-source and third-party licenses.

**Disclaimer and user responsibility.** To the fullest extent permitted by applicable law, the software and associated materials are provided “as is,” without warranty of any kind. Users assume the risks of their own acquisition, compilation, installation and use, and are responsible for complying with laws applicable to their conduct. Back up important data, isolate experimental workflows and verify automated output. To the fullest extent permitted by law, the maintainer disclaims liability for loss of data, damage to systems or other loss arising from such use. Mandatory statutory rights and liability that cannot lawfully be excluded remain unaffected.
