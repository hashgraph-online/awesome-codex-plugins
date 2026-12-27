// Every writer publishes a unique claim before looking for other claims. Two writers that overlap can
// both back off, but cannot both see themselves alone. Clean up only an exact, dead owner's files.
import { randomUUID } from "node:crypto";
import { mkdirSync, readdirSync, readFileSync, renameSync, rmdirSync, rmSync, unlinkSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { codexHome } from "./codexconfig.ts";

const conflict = () => Object.assign(new Error("Codex settings are being edited. Try again."), { key: "conflict.configChanged" });

export type Replace = (file: string, before: string | null, after: string | null, checkOther?: () => boolean) => void;

export function withConfigLock<T>(write: (replace: Replace) => T, busy: () => T = () => { throw conflict(); }): T {
  const dir = join(codexHome(), ".cam-config.lock");
  const claim = `${process.pid}-${randomUUID()}`;
  const release = (name: string) => {
    rmSync(join(dir, name, "pending"), { force: true });
    rmdirSync(join(dir, name));
  };
  mkdirSync(dir, { recursive: true, mode: 0o700 });
  try {
    mkdirSync(join(dir, claim), { mode: 0o700 });
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === "ENOENT") return busy(); // last writer removed the empty directory
    throw error;
  }
  try {
    for (const name of readdirSync(dir)) {
      if (name === claim) continue;
      const pid = /^(\d+)-[0-9a-f-]{36}$/.exec(name)?.[1];
      if (!pid) return busy();
      try { process.kill(Number(pid), 0); } catch (error) {
        if ((error as NodeJS.ErrnoException).code !== "ESRCH") return busy();
        try { release(name); } catch { return busy(); }
        continue;
      }
      return busy();
    }
    const pending = join(dir, claim, "pending");
    return write((...args) => replaceChecked(pending, ...args));
  } finally {
    release(claim);
    try { rmdirSync(dir); } catch { /* another writer has a claim */ }
  }
}

export function currentText(file: string): string | null {
  try { return readFileSync(file, "utf8"); } catch (error) {
    if ((error as NodeJS.ErrnoException).code === "ENOENT") return null;
    throw error;
  }
}

// Other programs need not take our lock. Recheck after staging, immediately before each rename or deletion.
// A failed rename must never fall back to truncating the user's file.
function replaceChecked(temp: string, file: string, before: string | null, after: string | null, checkOther?: () => boolean): void {
  try {
    if (after !== null) writeFileSync(temp, after, { flag: "wx", mode: 0o600 });
    if ((checkOther && !checkOther()) || currentText(file) !== before) throw conflict();
    if (after === null) unlinkSync(file);
    else renameSync(temp, file);
  } catch (error) {
    rmSync(temp, { force: true });
    throw error;
  }
}
