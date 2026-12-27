// Stands in for mill's sidecar, so that every session runs in mill-box: this starts the real one in there.
// scripts/mill-tick names it to mill, which runs `node <this file>` in the run's checkout. Without a
// mill-box this fails, and no session starts.
const { spawn } = require("node:child_process");
const child = spawn("/usr/local/bin/mill-box", ["node", "/usr/local/lib/mill-sidecar/dist/main.js"], { stdio: "inherit" });
for (const signal of ["SIGTERM", "SIGINT", "SIGHUP"]) process.on(signal, () => child.kill(signal));
child.on("exit", (code, signal) => process.exit(code ?? (signal ? 143 : 1)));
