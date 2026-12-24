// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
// Preloaded into Remotion Studio, which has no host option: keeps its port on the dashboard's private address only.
const net = require("net");
// The dashboard shows Studio in a frame, so it must not refuse to be framed.
const http = require("http");
const setHeader = http.ServerResponse.prototype.setHeader;
http.ServerResponse.prototype.setHeader = function (name, value) {
  if (/^(x-frame-options|content-security-policy)$/i.test(name)) return this;
  return setHeader.call(this, name, value);
};
const host = process.env.HUB_BIND, port = Number(process.env.HUB_BIND_PORT);
const listen = net.Server.prototype.listen;
net.Server.prototype.listen = function (first, ...rest) {
  if (first && typeof first === "object" && Number(first.port) === port) return listen.call(this, { ...first, host }, ...rest);
  if (Number(first) === port) return listen.call(this, { port, host }, ...rest.filter((x) => typeof x === "function"));
  // Studio opens more ports for itself. Without an address they would be open to the whole network.
  if (first && typeof first === "object" && first.port !== undefined && !first.host && !first.path) return listen.call(this, { ...first, host: "127.0.0.1" }, ...rest);
  if (first === undefined || first === null || typeof first === "function") return listen.call(this, { port: 0, host: "127.0.0.1" }, ...[first, ...rest].filter((x) => typeof x === "function"));
  if (/^\d+$/.test(String(first)) && !rest.some((x) => typeof x === "string")) return listen.call(this, { port: Number(first), host: "127.0.0.1" }, ...rest.filter((x) => typeof x === "function"));
  return listen.call(this, first, ...rest);
};
