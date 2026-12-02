# Handan Campus Photo-Guided Reconstruction: Buildings 56, 61 & Teaching Building 3

Author: `mycx-hz`

## Summary

This integration updates three adjacent academic landmarks on the Handan campus and their connecting courtyard on top of the latest upstream `main` (`687d27c`), while preserving all previously merged campus modules (including PR #1 27/42, PR #2 46/51 claimed neighbourhood & landing page, and PR #3 27/29/43 & WebVR):

- **56 Science Library (`buildings-56` + `landscape-tree-handan-library`)**: Restored E-plan footprint (south reading hall, west/east wings, central stem, north book stacks), enclosed east and west courtyards, south-wall glazed rainwalk and drainage grate in the west courtyard, courtyard planting, and 18 procedural embedded PBR materials (`web/lib/library-materials.ts`).
- **61 Second Teaching Building (`buildings-61` + cleaned `shared-02`)**: Restored 3-storey L-shaped layout, west plaque entrance, recessed east twin-column return staircase, north annex straight stair and courtyard kiosk/passage; removed the legacy building 61 placeholder and 4,428 overlapping detail triangles from `shared-02` without altering unrelated nodes or vertex buffers.
- **Third Teaching Building & Academic Courtyard (`handan-teaching3-structure`, `handan-teaching3-surface`, `landscape-tree-handan-teaching3`)**: Restored 4-storey north entrance portico, accessible ramp, cycle shelter, split-shell *Shuoguo* (pomegranate) sculpture with internal golden kernels, courtyard paths, and nine perimeter flowerbeds/trees.
- **Unified Registration & Neighbour Compatibility (`config/handan-registration.json`)**: Aligned all three buildings via uniform east-west scaling (`anchorX = -40.0`, `xScale = 0.9006`) so the east facade clears the campus road corridor (`X ∈ [53.2, 58.8]`). At runtime and during collision generation, superseded base road segments under the courtyard and the overlapping PR #2 lawn extension tab (`x >= -130.8` inside Library 56's courtyard) are pruned without modifying any upstream GLB files on disk.

## Rebuild & Validation

From the repository root:

```sh
# Optional: regenerate native study GLBs in Blender 4.4+
blender -b --python scripts/build_handan_photo_studies.py -- --model all --no-render

# Validate LODs, models, walking collision, unit tests, typecheck and Pages build
cd web
npm ci
npm run test:lod
npm run test:walk
npm run test:claimed
npx tsc --noEmit -p tsconfig.campus.json
npm run build:pages
```

## Verification Notes

- `scripts/validate_lods.py`: PASS — 188 assets, 3 LOD tiers, far-tier overview `49,842,944` bytes and `2,649,056` triangles (within the 2.65M initial triangle cap); Library 56 architectural geometry invariant across all three LOD tiers.
- `web/validate-models.mjs`: PASS — all 17 building modules load in Three.js with matching bounds and embedded textures; Hanbing, Teaching 4, Guanghua, Photo Integration, and Handan Study validators all pass.
- `web/validate-walk.mjs` & `npm run test:walk`: PASS — 140 sealed building polygons with 7 open courtyard holes; 21/21 walk tests pass (including PR #2 46/51, Library 56 south forecourt and east/west courtyards, gate barriers, and jumps).
- `npm run test:claimed`: PASS — PR #2 claimed integration, XR validation, and 12/12 claimed-walk tests pass.
- `npx tsc --noEmit -p tsconfig.campus.json` & `npm run build:pages`: PASS — 0 TypeScript errors, production Pages bundle succeeds cleanly.
