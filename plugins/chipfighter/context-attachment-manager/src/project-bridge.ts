// Private stdin/stdout of a trusted Node host. No socket, management commands,
// user-supplied export paths, or host identity fields inside tool arguments.
import { once } from "node:events";
import type { FileHandle } from "node:fs/promises";
import { createInterface } from "node:readline";
import { dataDir } from "./core/paths.ts";
import { ProjectStore } from "./core/project/store.ts";
import {
  ProjectError, type CatalogQuery, type Choice, type ProjectIdentity, type Publication, type View,
} from "./core/project/types.ts";
import { sdkReview } from "./core/review/sdk.ts";
import type { ProjectReviewInput } from "./core/review/sdk-types.ts";

type Hello = Pick<ProjectIdentity, "project" | "actor" | "session">;
type Request = { turn: string } & (
  | { action: "list"; query: CatalogQuery }
  | { action: "read"; id: string; view?: View; call?: string; stream?: "open" | "next" | "close" }
  | { action: "decide"; choice: Choice }
  | { action: "publish"; input: Publication }
  | { action: "review"; input: ProjectReviewInput }
);
type Transfer = { file: FileHandle; check: () => void; id: string; turn: string; remaining: number };

function invalid(): never { throw new ProjectError("invalid", "Invalid project request"); }

function operations(store: ProjectStore, hello: Hello) {
  const review = sdkReview(store);
  let current: Transfer | undefined;
  async function release() {
    const transfer = current;
    current = undefined;
    await transfer?.file.close();
  }
  async function chunk(who: ProjectIdentity, id: string, stream: string) {
    if (stream === "open") {
      if (current) invalid();
      const { file, version, check } = await store.download(id, who);
      current = { file, check, turn: who.turn, id, remaining: version.bytes };
    } else if (stream !== "next" && stream !== "close") invalid();
    if (current?.id !== id || current.turn !== who.turn) invalid();
    try {
      if (stream === "close" || !current.remaining) {
        await release();
        return null;
      }
      // One host pull per chunk. Recheck access after the asynchronous read
      // as well, before returning any bytes to the consumer.
      current.check();
      const data = Buffer.allocUnsafe(Math.min(current.remaining, 256 * 1024));
      const { bytesRead } = await current.file.read(data);
      if (!bytesRead) throw new ProjectError("unavailable", "Incomplete project original");
      current.remaining -= bytesRead;
      current.check();
      return data.toString("base64", 0, bytesRead);
    } catch (error) {
      await release();
      throw error;
    }
  }
  async function handle(message: Request) {
    const who: ProjectIdentity = { ...hello, host: "sdk", turn: message.turn };
    switch (message.action) {
      case "list": return store.list(who, message.query);
      case "read": {
        if (typeof message.id !== "string") invalid();
        if (message.stream !== undefined) return chunk(who, message.id, message.stream);
        return store.read({ ...who, call: message.call }, message.id, message.view);
      }
      case "decide": return store.decide(who, message.choice);
      case "review": return review(who, message.input);
      case "publish": {
        const { sharing, ...revision } = await store.publish(who, message.input);
        return revision;
      }
      default: invalid();
    }
  }
  return { handle, release };
}

async function send(message: object) {
  if (!process.stdout.write(JSON.stringify(message) + "\n")) await once(process.stdout, "drain");
}

function failure(error: unknown) {
  return error instanceof ProjectError ? { code: error.code, message: error.message }
    : { code: "bridge", message: "Project operation failed" };
}

async function run() {
  const input = createInterface({ input: process.stdin, crlfDelay: Infinity });
  let store: ProjectStore | undefined;
  let client: ReturnType<typeof operations> | undefined;
  try {
    for await (const line of input) {
      if (Buffer.byteLength(line) > 64 * 1024) invalid();
      if (!client) {
        const { project, actor, session }: Hello = JSON.parse(line);
        const hello = { project, actor, session };
        store = new ProjectStore(dataDir(), project);
        client = operations(store, hello);
        await send({ value: store.fingerprint({ ...hello, host: "sdk", turn: "connect" }) });
        continue;
      }
      try { await send({ value: await client.handle(JSON.parse(line)) }); }
      catch (error) { await send(failure(error)); }
    }
  } finally {
    input.close();
    await client?.release();
    store?.close();
  }
}

run().catch(async error => {
  process.exitCode = 1;
  await send(failure(error)).catch(() => {});
});
