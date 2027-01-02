### Recipe: quote, swap, check, sign, send, confirm (Node 22.12+, `npm i @solana/web3.js@3.2.1 @carbium/sdk@0.2.17`)

Contents, with the line each part starts on in this file:


Pass `dryRun: true` to stop before the signature: the checks have simulated the build by then, and its quote and amounts come back for you to show. Pass `minOut`, the least the user said yes to, and `maxPriorityLamports`: a transaction that brings less or pays a higher priority fee is not signed. Leave `cuPrice` unset for the default priority price; set it to pay your own.

```js
// carbium-swap.mjs
import { VersionedTransaction } from "@solana/web3.js";
import { swapRefusals, swapBalanceRefusals } from "@carbium/sdk";

const DOOR = "https://services.carbium.sh";
const KEY = process.env.CARBIUM_KEY?.trim(); // the FULL raw key, never the short c_serv_ prefix the dashboard lists
if (/[^!-~]/.test(KEY ?? "")) throw new Error("CARBIUM_KEY holds a character no key has"); // fetch would print the key
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// One JSON-RPC call. Retries ONLY 429 and 503 (and network errors), honouring retry-after-ms / Retry-After, max `tries`.
// Every other answer is returned or thrown at once: branch on error.code, never on the HTTP status alone.
export async function call(method, params, { tries = 4 } = {}) {
  for (let i = 1; ; i++) {
    let r, j = null;
    try {
      r = await fetch(DOOR, {
        method: "POST",
        headers: { "content-type": "application/json", "x-api-key": KEY },
        body: JSON.stringify({ jsonrpc: "2.0", id: 1, method, params }),
      });
      j = await r.json().catch(() => null);
    } catch (netErr) {
      if (i >= tries) throw netErr;
    }
    if (j && "result" in j && !j.error) return j.result;
    const status = r ? r.status : 0;
    const e = j?.error ?? { code: status, message: "HTTP " + status + " without a JSON-RPC body" };
    const retryable = status === 0 || status === 429 || status === 503 || (status >= 500 && !j?.error);
    if (!retryable || i >= tries) {
      throw Object.assign(new Error(`${method} ${e.code}: ${e.message}`), { http: status, code: e.code, data: e.data });
    }
    const hinted = Number(r?.headers.get("retry-after-ms")) || Number(r?.headers.get("retry-after")) * 1000 || 0;
    const backoff = Math.min(250 * 2 ** (i - 1), 4000);
    await sleep(Math.max(hinted, backoff) + Math.random() * 250); // jitter
  }
}

// Swap answers that mean "this quote is dead, quote again".
const REQUOTE = new Set([-32095, -32074, -32081, -32082, -32083, -32096]);
// -32093 at HTTP 200 codes that quoting again does not fix (gasless_out_short: ask a larger amount or less slippage).
const FINAL_93 = /^(gasless_payer_|token_)|^(gasless_unsupported|gasless_not_to_sol|payer_not_system|payer_absent|lamports_short|gasless_out_short|fee_payer_short|integrator_fee_invalid)$/;

// Poll until confirmed, failed, or the blockhash expires (block height past lastValidBlockHeight).
export async function confirm(sig, lastValidBlockHeight, pollMs = 1000) {
  for (;;) {
    const { value: [st] } = await call("getSignatureStatuses", [[sig]]);
    if (st?.err) return { status: "failed", err: st.err, slot: st.slot };
    if (st && (st.confirmationStatus === "confirmed" || st.confirmationStatus === "finalized")) {
      return { status: "confirmed", slot: st.slot };
    }
    const height = await call("getBlockHeight", [{ commitment: "confirmed" }]);
    if (height > lastValidBlockHeight) {
      const { value: [last] } = await call("getSignatureStatuses", [[sig], { searchTransactionHistory: true }]);
      if (last?.err) return { status: "failed", err: last.err, slot: last.slot };
      if (last?.confirmationStatus) return { status: "confirmed", slot: last.slot };
      return { status: "expired" }; // never landed; safe to quote again
    }
    await sleep(pollMs);
  }
}

// quote -> swap -> sign -> send -> confirm. Quotes again (max `rounds`) on a dead quote, expiry, or slippage (6004).
export async function swap(wallet, { src, dst, amountIn, slippageBps = 50, dex, cuPrice, rounds = 3, minOut, maxPriorityLamports, dryRun = false }) {
  for (let round = 1; round <= rounds; round++) {
    let q;
    try {
      q = await call("quote", [{ src_mint: src, dst_mint: dst, amount_in: String(amountIn), slippage_bps: slippageBps, ...(dex ? { dex } : {}) }]);
    } catch (e) {
      if (e.code === -32053 && e.data?.max_amount_in) throw Object.assign(e, { hint: "send well under " + e.data.max_amount_in });
      throw e; // -32051 (read e.data.why) / -32054 / -32055 / -32602 / 401 / 403: retrying now changes nothing
    }
    if (q.partial) console.warn(`partial: fills ${q.srcAmountIn} of ${q.requestedAmountIn}`);

    let s;
    try {
      s = await call("swap", [{ quote_id: q.quoteId, user_pubkey: wallet.publicKey.toBase58(), ...(cuPrice != null ? { compute_unit_price_micro_lamports: cuPrice } : {}) }]);
    } catch (e) {
      if (REQUOTE.has(e.code) || (e.code === -32093 && e.http === 200 && !FINAL_93.test(e.data?.code ?? ""))) continue;
      throw e; // -32098 gate (see e.data), -32099, a final -32093 code, -32602, or 503s that outlived retries
    }

    const check = { user: wallet.publicKey.toBase58(), quote: q, ...(minOut ? { minAmountOut: minOut } : {}), ...(maxPriorityLamports ? { maxPriorityLamports } : {}) };
    const rpc = { simulateTransaction: (t, c) => call("simulateTransaction", [t, c]) }; // to check independently, simulate on an RPC another party runs
    const why = [...swapRefusals(s.transaction, check), ...(await swapBalanceRefusals(rpc, s.transaction, check))];
    if (why.length) throw new Error(`not signed: ${why.join("; ")}`);
    if (dryRun) return { quote: q, build: s }; // checked and simulated, not signed
    const tx = VersionedTransaction.deserialize(Buffer.from(s.transaction, "base64"));
    await tx.sign([wallet]); // wallet = Keypair for user_pubkey: fee payer and only signer (web3.js 3 signs asynchronously)
    const wire = Buffer.from(tx.serialize()).toString("base64");

    const sig = await call("sendTransaction", [wire, { encoding: "base64", skipPreflight: true }]);
    const res = await confirm(sig, s.lastValidBlockHeight);
    if (res.status === "confirmed") return { sig, ...res, quote: q, build: s };
    if (res.status === "expired") continue;
    const custom = res.err?.InstructionError?.[1]?.Custom;
    if (custom === 6004) continue; // under the slippage floor: the price moved, quote again
    throw Object.assign(new Error("swap failed on chain: " + JSON.stringify(res.err)), { sig, err: res.err });
  }
  throw new Error(`no landed swap after ${rounds} rounds`);
}
```

Usage:

```js
import fs from "node:fs";
import { Keypair } from "@solana/web3.js";
import { swap } from "./carbium-swap.mjs";

const wallet = await Keypair.fromSecretKey(Uint8Array.from(JSON.parse(fs.readFileSync(process.env.WALLET_PATH, "utf8")))); // solana-keygen JSON; web3.js 3 builds it asynchronously
const { AMOUNT_IN, MIN_OUT, MAX_PRIORITY } = process.env; // what the user said yes to: what leaves, the least that arrives, the most the priority fee may be
try {
  const r = await swap(wallet, {
    src: "So11111111111111111111111111111111111111112",   // SOL
    dst: "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",  // USDC
    amountIn: AMOUNT_IN ?? 10_000_000,                     // 0.01 SOL in lamports
    slippageBps: MIN_OUT ? 25 : 50,                        // tighter after the yes, so that a small move of the price does not undo it
    rounds: 1,                                             // each further round quotes again, at a new price
    minOut: MIN_OUT,
    maxPriorityLamports: Number(MAX_PRIORITY) || undefined,
    dryRun: !MIN_OUT,                                      // without a yes nothing is signed
  });
  if (!MIN_OUT) {
    const priority = 2 * r.build.priorityFeeLamports; // room for the network's price to move
    console.log(`not signed. Leaves: ${r.quote.srcAmountIn}. Arrives, at least: ${r.build.minAmountOut}. Fees in lamports: 5000 network, up to ${priority} priority, up to ${r.build.rentLamports} rent.`);
    console.log(`After the user's yes, run it again with AMOUNT_IN=${r.quote.srcAmountIn} MIN_OUT=${r.build.minAmountOut} MAX_PRIORITY=${priority}`);
  }
  else console.log("landed", r.sig, "slot", r.slot, "got at least", r.build.minAmountOut);
} catch (e) {
  if (e.code === -32051) console.log("no route:", e.data?.why);           // see the why table
  else if (e.code === -32098) console.log("token gate:", e.data);         // hold gate_min of gate_mint
  else if (e.http === 402) console.log(e.data?.reason === "FREE_QUOTES_SPENT" ? "this month's free quotes are used up: take a quote plan" : "credits exhausted: buy a plan or upgrade");
  else if (e.http === 401 || e.http === 403) console.log("key/scope/module:", e.message);
  else throw e;
}
```

`@solana/kit` variant of the signing step (`npm i @solana/kit@8.7.0 @carbium/sdk@0.2.17`):

```js
import {
  getBase64Encoder, getTransactionDecoder, signTransaction,
  getBase64EncodedWireTransaction, getSignatureFromTransaction,
} from "@solana/kit";
import { swapRefusals, swapBalanceRefusals } from "@carbium/sdk";

// keyPair: CryptoKeyPair for user_pubkey (createKeyPairFromBytes)
// check: { user: its address, quote: q, minAmountOut: the least the user said yes to }
// rpc: the recipe's rpc (kit's createSolanaRpc answers bigint balances the check does not read)
export async function signSwap(b64, keyPair, check, rpc) {
  const why = [...swapRefusals(b64, check), ...(await swapBalanceRefusals(rpc, b64, check))];
  if (why.length) throw new Error(`not signed: ${why.join("; ")}`);
  const tx = getTransactionDecoder().decode(getBase64Encoder().encode(b64));
  const signed = await signTransaction([keyPair], tx);
  return { wire: getBase64EncodedWireTransaction(signed), sig: getSignatureFromTransaction(signed) };
}
// then: call("sendTransaction", [wire, { encoding: "base64", skipPreflight: true }]) and confirm(sig, s.lastValidBlockHeight)
```

