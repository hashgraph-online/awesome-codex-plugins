// GitHub Action entry. Inputs arrive as environment variables and never touch a shell.
import { run } from "./foundation.mjs";
const args = ["scan"];
for (const k of ["url", "dir", "repo", "origin", "max-pages", "out", "fail-on", "min-score", "baseline"]) {
  const v = process.env[`INPUT_${k.toUpperCase()}`]?.trim();
  if (v) args.push(`--${k}=${v}`);
}
await run(args);
