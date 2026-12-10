#!/usr/bin/env python3
"""Bundle the Unity WebGL build in Build/ into one self-contained HTML file."""
import base64, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
BUILD = ROOT / "Build"

DATA = BUILD / "slope-2-v25051901.data.unityweb"
FRAMEWORK = BUILD / "slope-2-v25051901.framework.js.unityweb"
CODE = BUILD / "slope-2-v25051901.wasm.unityweb"
LOADER = BUILD / "slope-2-v25051901.loader.js"

OUT = ROOT / "singlefile.html"

TEMPLATE = """<!DOCTYPE html>
<html lang="en-us">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no">
<title>Slope 2</title>
<style>
  html, body, #unity-container, #unity-canvas {
    width: 100%; height: 100%; margin: 0; overflow: hidden; background: #000;
  }
  #unity-container { position: fixed; inset: 0; }
  #unity-canvas { display: block; }
  .loading-wrapper {
    position: absolute; inset: 0; background: #000;
    display: flex; flex-direction: column; justify-content: center; align-items: center;
    font-family: Arial, Helvetica, sans-serif; color: #fff;
  }
  .loading-title { font-size: 34px; letter-spacing: 4px; text-transform: uppercase; opacity: .9; }
  .loading-progress {
    width: 300px; height: 20px; background: #333; border-radius: 10px;
    overflow: hidden; margin: 22px 0 12px;
  }
  .loading-progress-fill {
    width: 0%; height: 100%; background: #4CAF50; transition: width .2s ease;
  }
  .loading-text { font-size: 14px; color: #bbb; }
</style>
</head>
<body>
<div id="unity-container"><canvas id="unity-canvas"></canvas></div>
<div id="loading-wrapper" class="loading-wrapper">
  <div class="loading-title">Slope 2</div>
  <div class="loading-progress"><div id="progress-fill" class="loading-progress-fill"></div></div>
  <div id="loading-text" class="loading-text">Preparing game...</div>
</div>
<script>
// The build expects the hosting portal's global config object; stub it so the
// game runs standalone with no ad SDK or telemetry calls.
window.config = window.config || { gameId: "", buildAPI: "", eventLog: false, referrer: "" };
</script>
<script>
@@LOADER@@
</script>
<script>
window.EMBEDDED_BUILD = (function () {
  var gz = {
    data: "@@DATA@@",
    framework: "@@FRAMEWORK@@",
    code: "@@CODE@@"
  };

  function b64ToBytes(b64) {
    var bin = atob(b64);
    var out = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  }

  function gunzip(bytes) {
    if (typeof DecompressionStream === "undefined") return null;
    var stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
    return new Response(stream).arrayBuffer().then(function (buf) {
      return new Uint8Array(buf);
    });
  }

  return { gz: gz, b64ToBytes: b64ToBytes, gunzip: gunzip };
})();
</script>
<script>
(function () {
  var fill = document.getElementById("progress-fill");
  var label = document.getElementById("loading-text");
  var wrapper = document.getElementById("loading-wrapper");
  var container = document.getElementById("unity-container");
  var canvas = document.getElementById("unity-canvas");

  function setProgress(p, text) {
    fill.style.width = Math.max(0, Math.min(100, p)) + "%";
    if (text) label.textContent = text;
  }

  function fail(msg, err) {
    if (err) console.error(err);
    label.textContent = msg;
  }

  var assets = {};

  function loadAsset(name, key) {
    var gz = window.EMBEDDED_BUILD.b64ToBytes(window.EMBEDDED_BUILD.gz[key]);
    var raw = window.EMBEDDED_BUILD.gunzip(gz);
    if (!raw) return Promise.resolve(gz); // let Unity inflate it itself
    return raw.then(function (bytes) { assets[name] = bytes; });
  }

  // Serves the embedded assets to the Unity loader instead of the network.
  var nativeFetch = window.fetch ? window.fetch.bind(window) : null;
  window.fetch = function (input, init) {
    var url = typeof input === "string" ? input : (input && input.url);
    if (url && Object.prototype.hasOwnProperty.call(assets, url)) {
      var bytes = assets[url];
      return Promise.resolve(new Response(bytes, {
        status: 200,
        headers: {
          "Content-Length": String(bytes.length),
          "Content-Type": url === "code" ? "application/wasm" : "application/octet-stream"
        }
      }));
    }
    if (nativeFetch) return nativeFetch(input, init);
    return Promise.reject(new Error("Network unavailable: " + url));
  };

  setProgress(5, "Unpacking game files...");
  Promise.all([
    loadAsset("data", "data"),
    loadAsset("framework", "framework"),
    loadAsset("code", "code")
  ]).then(function () {
    setProgress(25, "Starting engine...");
    return createUnityInstance(canvas, {
      dataUrl: "data",
      frameworkUrl: "framework",
      codeUrl: "code",
      productName: "Slope 2",
      productVersion: "1.0.0",
      showBanner: function (msg, type) {
        if (type === "error") fail(msg);
        else console.warn(msg);
      }
    }, function (progress) {
      var pct = 25 + Math.round(progress * 75);
      setProgress(pct, progress < 1 ? "Loading: " + Math.round(progress * 100) + "%" : "Starting game...");
    });
  }).then(function () {
    setProgress(100, "Ready");
    wrapper.style.display = "none";
    container.style.display = "block";
  }).catch(function (err) {
    fail("Error loading game. Your browser may need to support WebGL 2.", err);
  });
})();
</script>
</body>
</html>
"""


def b64(path):
    return base64.b64encode(path.read_bytes()).decode("ascii")


def main():
    loader = LOADER.read_text(encoding="utf-8")
    html = (TEMPLATE
        .replace("@@LOADER@@", loader)
        .replace("@@DATA@@", b64(DATA))
        .replace("@@FRAMEWORK@@", b64(FRAMEWORK))
        .replace("@@CODE@@", b64(CODE)))
    OUT.write_text(html, encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size / 1048576:.1f} MB)")


if __name__ == "__main__":
    main()
