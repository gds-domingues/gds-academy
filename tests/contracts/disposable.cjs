// Chrome contra um projeto descartável. Nenhum volume do piloto é compartilhado.
const {
  chromium,
  expect,
} = require("../../design/base/node_modules/@playwright/test");
const {
  AxeBuilder,
} = require("../../design/base/node_modules/@axe-core/playwright");
const { randomBytes } = require("node:crypto");
const { execFileSync } = require("node:child_process");
const { readFileSync } = require("node:fs");
const assert = require("node:assert/strict");
const name = "gds-scenario-" + randomBytes(10).toString("hex") + "-demo";
const linux = (args, input) =>
  execFileSync("wsl.exe", ["-d", "Ubuntu", "-u", "root", "--", ...args], {
    input,
    windowsHide: true,
    encoding: "utf8",
    stdio: ["pipe", "pipe", "pipe"],
  });
const port = linux([
  "python3",
  "-c",
  "import socket; s=socket.socket();s.bind(('127.0.0.1',0));print(s.getsockname()[1])",
]).trim();
const baseURL = "http://127.0.0.1:" + port;
function dc(args, input) {
  return linux(
    [
      "env",
      "APP_BIND=127.0.0.1",
      "APP_PORT=" + port,
      "DEMO_MODE=true",
      "DJANGO_CSRF_TRUSTED_ORIGINS=" + baseURL,
      "docker",
      "compose",
      "-p",
      name,
      ...args,
    ],
    input,
  );
}
const py = (code) => dc(["exec", "-T", "api", "python", "-"], code);

module.exports = {
  chromium,
  expect,
  AxeBuilder,
  assert,
  linux,
  name,
  baseURL,
  dc,
  py,
  randomBytes,
  readFileSync,
};
