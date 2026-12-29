// Run the existing in-memory PDF parser in a time- and heap-limited process.
// Only full-document grants allow derived PDF bytes. Restricted grants use PNG.
import { readFileSync } from "node:fs";
import { pdfWithPages } from "../pdf.ts";
import { maxBytes } from "./render-process.ts";

// A real import keeps this entry reachable in both the TypeScript plugin and
// the compiled SDK, whose packaging follows the emitted module graph.
export const pdfScript = import.meta.filename;
if (process.argv[1] === pdfScript) {
  const result = pdfWithPages(readFileSync(0), [Number(process.argv[2])]);
  if (!result || result.length > maxBytes) process.exitCode = 1;
  else process.stdout.write(result);
}
