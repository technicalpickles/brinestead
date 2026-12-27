// Stands in for mill's sidecar on `--workspace local`: runs the real one in mill-box.
// mill starts it as `node <this file>`, in the run's checkout.
const { spawn } = require("node:child_process");
const child = spawn("/usr/local/bin/mill-box", ["node", "/usr/local/lib/mill-sidecar/dist/main.js"], { stdio: "inherit" });
for (const signal of ["SIGTERM", "SIGINT", "SIGHUP"]) process.on(signal, () => child.kill(signal));
child.on("exit", (code, signal) => process.exit(code ?? (signal ? 143 : 1)));
