import fs from "node:fs";
const read = fs.readFileSync;
fs.readFileSync = function (path, ...args) {
  const data = read.call(this, path, ...args);
  if (String(path).endsWith("portal_realtime_v3_3.html") && typeof data === "string") {
    return data.replaceAll("?displayCurve(displayRGB):displayRGB", "?displayRGB:displayRGB");
  }
  return data;
};
await import("../../material-view/benchmark_playback.mjs");
