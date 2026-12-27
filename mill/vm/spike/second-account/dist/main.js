// Stands in for mill's sidecar on `--workspace local`: gives the model's account this run's checkout and
// socket, then runs the real sidecar as that account. mill starts it as `node <this file>`.
const { execFileSync, spawn } = require("node:child_process");
const { dirname } = require("node:path");

const account = "mill-model";
const socket = process.env.WORKSPACE_SOCKET;
const run = dirname(process.cwd());
const acl = (...args) => execFileSync("setfacl", args, { env: { PATH: "/usr/bin:/bin" } });
acl("-m", `u:${account}:x`, run);
// Only mill's own files: the model's account owns the ones it made, and mill can't change those.
execFileSync("find", [process.cwd(), "-user", "mill", "!", "-type", "l", "-exec", "setfacl", "-m", `u:${account}:rwX`, "{}", "+"]);
execFileSync("find", [process.cwd(), "-user", "mill", "-type", "d", "-exec", "setfacl", "-m", `d:u:${account}:rwX,d:u:mill:rwX`, "{}", "+"]);
if (socket) acl("-m", `u:${account}:rw`, socket);
for (const dir of [dirname(socket ?? run), process.env.TMPDIR].filter(Boolean)) acl("-m", `u:${account}:rwx`, dir);

// `mill run` has a proxy setting only for machines.
process.env.HTTPS_PROXY = "http://127.0.0.1:3128";
process.env.NO_PROXY = "127.0.0.1,localhost";
// git won't work in a checkout that another account owns unless it's told to.
Object.assign(process.env, { GIT_CONFIG_COUNT: "1", GIT_CONFIG_KEY_0: "safe.directory", GIT_CONFIG_VALUE_0: "*" });
const names = Object.keys(process.env).filter((name) => !["HOME", "USER", "LOGNAME", "PATH"].includes(name));
const child = spawn(
  "sudo",
  ["-n", "-H", "-u", account, `--preserve-env=${names.join(",")}`, "--", "/usr/local/bin/node", "/usr/local/lib/mill-sidecar/dist/main.js"],
  { stdio: "inherit" },
);
for (const signal of ["SIGTERM", "SIGINT", "SIGHUP"]) process.on(signal, () => child.kill(signal));
child.on("exit", (code, signal) => process.exit(code ?? (signal ? 143 : 1)));
