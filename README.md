# Single-file Slope 2

The whole Unity WebGL build of **Slope 2** bundled into one self-contained HTML file.

## Use it

Open `singlefile.html` — that's it. No server, no `Build/` folder, no network access needed.
`index.html` just redirects there so GitHub Pages works too.

## What's inside

`singlefile.html` embeds, as base64 gzip, everything the Unity loader would normally fetch:

| Embedded | Source file |
| --- | --- |
| data | `Build/slope-2-v25051901.data.unityweb` |
| framework | `Build/slope-2-v25051901.framework.js.unityweb` |
| code | `Build/slope-2-v25051901.wasm.unityweb` |

At startup the page inflates the gzip blobs with `DecompressionStream`, then hands them to
`createUnityInstance` through an in-page `fetch` shim, so the loader never touches the network.

## Heads-up on this particular build

The Unity player boots from the single file, but the uploaded game itself calls the
GmSoft/GameMonetize portal SDK that its original host page supplied. Without that SDK the game
sits on a black canvas — the unmodified `Build/` files served the normal way behave exactly the
same, so this is a property of the upload, not the bundling.

`window.config` is stubbed in the page (`gameId`, `buildAPI`, `eventLog`, `referrer`) so the
framework does not throw on startup and no ad or telemetry calls are attempted.

## Rebuild

After replacing anything in `Build/`:

```bash
python3 tools/build_singlefile.py
```

`tools/smoke_test.mjs` (Playwright) loads the result in headless Chromium and reports whether the
engine booted.
