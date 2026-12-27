// The Cargo half of audit-lockfiles.cjs, which loads it: whether Cargo.lock is what Cargo resolves from the
// manifests, and what the OSV database says about the crates in it.
"use strict";
const { spawnSync } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

// osv-scanner says clean for a database that is empty, so each audit carries crates that are known to be
// vulnerable, as audit-lockfiles.cjs does for npm. A lockfile may hold several versions of a crate, so these
// never replace one the repository uses.
const PLANTED = [["rustc-serialize", "0.3.24"], ["ammonia", "3.1.0"], ["time", "0.1.43"]];

const CRATES_IO = new Set(["registry+https://github.com/rust-lang/crates.io-index", "sparse+https://index.crates.io/"]);

// Cargo and osv-scanner get these variables only, so none of the run's tokens and no CARGO_ setting.
const ENV = /^(PATH|HOME|TMPDIR|RUSTUP_HOME|RUSTUP_TOOLCHAIN|(HTTPS?|NO)_PROXY|SSL_CERT_(FILE|DIR))$/i;

const isConfig = (file) => /(^|\/)\.cargo\/config(\.toml)?$/.test(file);
// The parts of .cargo/config.toml that change which crates Cargo gets, or could.
const REDIRECTS = /\b(source|patch|paths|registry|registries|include)\b/;

// packagesIn reads the [[package]] entries of a lockfile, in the form Cargo writes them.
function packagesIn(lock) {
  return lock.split(/^\[\[package\]\]$/m).slice(1).map((entry) => {
    const field = (name) => new RegExp(`^${name} = "([^"\\n]*)"$`, "m").exec(entry.split(/^\[/m)[0])?.[1];
    return { name: field("name"), version: field("version"), source: field("source") };
  });
}

// checker returns check(lockfile, old), which says what is wrong with HEAD's lockfile, the names of the crates
// in the repository itself, and what was and is vulnerable. It throws if it could not tell.
module.exports = function checker({ base, before, after, changed, git, code, deadline }) {
  // Outside the checkout, because Cargo reads .cargo/config.toml from every folder above it.
  const scratch = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), "audit-cargo-")));
  process.on("exit", () => fs.rmSync(scratch, { recursive: true, force: true }));
  const tree = path.join(scratch, "tree");
  const bin = path.join(scratch, "bin");
  fs.mkdirSync(tree);
  fs.mkdirSync(bin);
  // Cargo is told to fetch git sources with this, so it can't.
  fs.writeFileSync(path.join(bin, "git"), "#!/bin/sh\nexit 1\n", { mode: 0o755 });
  const env = {
    ...Object.fromEntries(Object.entries(process.env).filter(([name]) => ENV.test(name))),
    PATH: `${bin}:${process.env.PATH}`,
    // A new one, because the session can write the user's.
    CARGO_HOME: path.join(scratch, "home"),
    CARGO_NET_GIT_FETCH_WITH_CLI: "true",
    // Without this, the resolver of edition 2024 asks rustc for its version, to choose among versions that the
    // lockfile has already chosen.
    CARGO_RESOLVER_INCOMPATIBLE_RUST_VERSIONS: "allow",
  };

  function run(command, args, cwd) {
    const result = spawnSync(command, args, {
      cwd, env, encoding: "utf8", maxBuffer: 1 << 30, timeout: Math.max(1, deadline - Date.now()), killSignal: "SIGKILL",
    });
    if (result.error) throw new Error(`${command} did not finish, ${code(result.error.code)}`);
    return result;
  }

  function write(file, text) {
    fs.mkdirSync(path.dirname(path.join(tree, file)), { recursive: true });
    fs.writeFileSync(path.join(tree, file), text);
  }

  // Cargo looks for source files by name to tell what a crate builds, and reads none of them to resolve.
  let exported = false;
  function exportTree() {
    if (exported) return;
    for (const file of after) {
      if (path.posix.basename(file) === "Cargo.toml") write(file, git("show", `HEAD:${file}`));
      else if (file.endsWith(".rs")) write(file, "");
    }
    exported = true;
  }

  // resolve has Cargo resolve the manifests, starting from HEAD's lockfile. Cargo keeps every entry that fits and
  // replaces the rest, so an unchanged file is what it would build. Nothing is compiled, and no build script runs.
  function resolve(lockfile, lock) {
    const dir = path.join(tree, path.posix.dirname(lockfile));
    exportTree();
    write(lockfile, lock);
    const failed = (result) => new Error(`cargo could not resolve it, ${code(/^error: (.*)/m.exec(result.stderr)?.[1] ?? result.status)}`);
    const metadata = run("cargo", ["metadata", "--no-deps", "--format-version=1"], dir);
    if (metadata.status !== 0) throw failed(metadata);
    if (JSON.parse(metadata.stdout).workspace_root !== dir) throw new Error("Cargo uses the lockfile of a workspace above it");
    const update = run("cargo", ["update", "--workspace"], dir);
    if (/checksum for .* changed between lock files|checksum for .* was not previously calculated/.test(update.stderr)) {
      return ["a checksum in it is not the one crates.io has"];
    }
    // crates.io answered, and has nothing that the manifests accept.
    if (/^error: failed to select a version/m.test(update.stderr)) return [failed(update).message];
    if (update.status !== 0) throw failed(update);
    const resolved = fs.readFileSync(path.join(tree, lockfile), "utf8");
    if (resolved === lock) return [];
    const names = (text) => new Set(packagesIn(text).map(({ name, version }) => `${name}@${version}`));
    const [said, got] = [names(lock), names(resolved)];
    const wrong = [
      ...[...said].filter((name) => !got.has(name)).map((name) => `it has ${code(name)}, and Cargo doesn't resolve to that`),
      ...[...got].filter((name) => !said.has(name)).map((name) => `Cargo resolves to ${code(name)}, and it doesn't have that`),
    ];
    return wrong.length ? wrong : ["Cargo writes it differently, with the same crates"];
  }

  // audit returns a Map of crate name to {advisories, copies}, as the npm audit does.
  function audit(packages) {
    const crates = packages.filter(({ source }) => CRATES_IO.has(source)).map(({ name, version }) => [name, version]);
    const has = ([name, version]) => crates.some((crate) => crate[0] === name && crate[1] === version);
    const planted = PLANTED.filter((crate) => !has(crate));
    // Only crates.io's, so the name of a private crate is never sent.
    const lock = [...crates, ...planted]
      .map(([name, version]) => `[[package]]\nname = "${name}"\nversion = "${version}"\nsource = "${[...CRATES_IO][0]}"\n`);
    const dir = path.join(scratch, "osv");
    fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(path.join(dir, "Cargo.lock"), `version = 4\n\n${lock.join("\n")}`);
    const result = run("osv-scanner", ["scan", "source", "--lockfile=Cargo.lock", "--format=json", "--no-resolve"], dir);
    // 1 is for findings, and there is always a planted one.
    let found;
    try {
      found = JSON.parse(result.stdout).results.flatMap((source) => source.packages);
    } catch {
      throw new Error("osv-scanner printed no report");
    }
    const vulnerable = ([name, version]) => found.some((entry) => entry.package.name === name && entry.package.version === version);
    if (result.status !== 1 || !PLANTED.some(vulnerable)) {
      throw new Error("osv-scanner did not report a crate that is known to be vulnerable, so its answer means nothing");
    }
    const report = new Map();
    for (const { package: { name, version }, vulnerabilities } of found) {
      if (planted.some((crate) => crate[0] === name && crate[1] === version)) continue;
      // An advisory can be in the database twice, from RustSec and from GitHub, with different ranges. Both go by
      // GitHub's id, so one is gone only when neither matches. RustSec's notices, such as "unmaintained", have
      // no fix to move to.
      const advisories = vulnerabilities
        .filter(({ affected }) => !affected?.some((range) => range.database_specific?.informational))
        .map(({ id, aliases = [] }) => [id, ...aliases].filter((name) => name.startsWith("GHSA-")).sort()[0] ?? id);
      if (!advisories.length) continue;
      const entry = report.get(name) ?? { advisories: new Set(), copies: [] };
      for (const id of advisories) entry.advisories.add(id);
      entry.copies.push([name, version]);
      report.set(name, entry);
    }
    return report;
  }

  return function check(lockfile, old) {
    if (!after.includes(path.posix.join(path.posix.dirname(lockfile), "Cargo.toml"))) throw new Error("no Cargo.toml beside it");
    if (changed.some(isConfig)) throw new Error("this change alters a `.cargo/config.toml`, and the check doesn't use one");
    const redirect = after.filter(isConfig).find((file) => REDIRECTS.test(git("show", `HEAD:${file}`)));
    if (redirect) throw new Error(`${code(redirect)} may change where crates come from`);
    // Cargo takes either line ending, and writes the one it found.
    const read = (rev, file) => git("show", `${rev}:${file}`).toString().replace(/\r\n/g, "\n");
    const lock = read("HEAD", lockfile);
    const packages = packagesIn(lock);
    const foreign = packages.find(({ source }) => source && !CRATES_IO.has(source));
    if (foreign) throw new Error(`${code(foreign.name)} comes from ${code(foreign.source)}, not crates.io`);
    const wrong = resolve(lockfile, lock);
    if (wrong.length) return { wrong };
    return {
      wrong,
      local: new Set(packages.filter(({ source }) => !source).map(({ name }) => name)),
      was: before.includes(old) ? audit(packagesIn(read(base, old))) : new Map(),
      is: audit(packages),
    };
  };
};
