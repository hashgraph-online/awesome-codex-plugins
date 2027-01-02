### Quotes over gRPC (Carbon Quotes)

Contents, with the line each part starts on in this file:

- Fields: line 43
- Refusals: line 55
- Check, then sign: line 78
- Make a client: line 82

Carbon Quotes serves `quote`, `swap`, `prices` and `health` over gRPC, with the key, quote plan, limits and answers of the JSON-RPC methods. A quote made on one can be swapped on the other: `Swap` takes a `quoteId` from JSON-RPC, and JSON-RPC's `swap` takes a `quote_id` from gRPC.

- Address: `services.carbium.sh:2053`, TLS. Port 443 answers too, for networks that let only 443 out; 2053 is the direct way. The service is `carbium.quotes.v1.CarbonQuotes`, with four calls of one request and one answer: `Quote`, `Swap`, `Prices` and `Health`.
- Contract: `proto/carbium/quotes/v1/quotes.proto` in this skill's folder. Clients and `grpcurl` read the calls from this file.
- Key: metadata `x-token`, `x-api-key` or `authorization` (`Bearer <key>`), the same full key. With no key, a call counts against the no-key allowance per IP address at the top of `references/quote-and-swap.md`, one allowance for both ways.
- The Carbon Stream on port 9443 is a separate service, with its own `.proto` and its own plans.

With a Carbium SDK you need no `.proto` file. Install the gRPC part, import it where the language needs it, and change the line that makes the client. Methods, params, answers, errors and retries stay the same, and every other call goes over HTTP as before.

| SDK | Install | The client |
|---|---|---|
| TypeScript, Node only | `npm install @connectrpc/connect@2.4.2 @connectrpc/connect-node@2.4.2 @bufbuild/protobuf@2.17.0` | `createCarbium({ apiKey, fetch: carbonQuotes() })`, with `carbonQuotes` from `@carbium/sdk/quotes` |
| Python | `pip install 'carbium[quotes]==0.2.14'` | `Carbium(os.environ.get("CARBIUM_KEY"), http_client=http)` inside `with carbon_quotes() as http:`, with `carbon_quotes` from `carbium.quotes` |
| Rust | `cargo add carbium@0.2.15 --features quotes` | `Carbium::new(ClientOptions::default())?.with_carbon_quotes()?` |
| Go | `go get github.com/carbium-sh/carbium-go/quotes@v0.1.0` | `carbium.NewClient(os.Getenv("CARBIUM_KEY"), &carbium.Options{HTTPClient: quotes.HTTPClient()})` |

The SDKs connect to `services.carbium.sh` on port 443. To make a client of your own, go on here.

Copy the skill's `proto/` folder beside your code and ask a first quote (0.01 SOL to USDC):

```bash
SKILL=/path/to/this/skill
cp -r "$SKILL/proto" .
grpcurl -import-path proto -proto carbium/quotes/v1/quotes.proto -H "x-token: $CARBIUM_KEY" \
  -d '{
    "src_mint": "So11111111111111111111111111111111111111112",
    "dst_mint": "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",
    "amount_in": "10000000",
    "slippage_bps": 50
  }' \
  services.carbium.sh:2053 carbium.quotes.v1.CarbonQuotes/Quote
```

#### Fields

The fields are the JSON-RPC params and results in snake_case (`txVersion` is `tx_version`, `minAmountOut` is `min_amount_out`), and the rules in the tables of `references/quote-and-swap.md` hold for them.

- Amounts are `uint64` in base units, where JSON-RPC has decimal strings. In JavaScript load them as strings and count with `BigInt`.
- `transaction` is the bytes that JSON-RPC sends as base64. A row of `Prices` is a message with `mint`, `price_usd`, `tvl_usd` and `quote_mint`.
- A field marked `optional` tells unset from 0. `slippage_bps` is required: unset is refused, never read as 0. `compute_unit_price_micro_lamports` at 0 is a price of 0; unset, it is the network's.
- An unset field of an answer is one that JSON-RPC leaves out or answers as `null`: `price_usd` unset means no price, `rent_lamports` unset means not known.
- An empty `dex` list means every venue, and an empty `mints` list the whole price table. If your code fills the list, check that it is not empty before you send it.
- `fee_payer` on `SwapRequest` is the string form alone, the gasless swap to SOL. The object form, a payer that is not paid back, is JSON-RPC's `swap` only.
- `more`, on `QuoteRequest` and `SwapRequest`, carries a param newer than your copy of the file, under its JSON-RPC name: `{"more":{"<name>":{"whole":1}}}`. A value is one of `text`, `flag`, `whole` and `fraction`, and a call takes at most 8. The rules for a name not listed (top of `references/quote-and-swap.md`) hold here too.

#### Refusals

A refusal is a gRPC status with JSON-RPC's `error.message` as its text. Its details hold a `QuoteError` with JSON-RPC's `code` and `http_status`, so the refusal tables of `references/quote-and-swap.md` apply, and with `reason`, `why`, `retryable`, `retry_after_ms` and `data_json` (`error.data` as JSON text; with `data_cut` true it was too large and is left out). When JSON-RPC sends `Retry-After`, `retry_after_ms` holds that wait and the details also hold a `google.rpc.RetryInfo` with it. The answer's metadata carries `x-request-id`.

| Status | JSON-RPC's HTTP status and code | What to do |
|---|---|---|
| `INVALID_ARGUMENT` | 400 `-32600`, `-32602`, `-32052` | Fix the request: the message names the param. Do not send it again unchanged. |
| `UNAUTHENTICATED` | 401 `-32001` | The key is wrong or revoked, or lacks the QUOTE scope. Fix the key. |
| `PERMISSION_DENIED` | 403 `-32001`, `-32050` | The key's IP allowlist does not hold this address, or the account lacks the quote module. |
| `NOT_FOUND` | 200 `-32051`, `-32054` | No route, or no live pool. Act on `why`. |
| `FAILED_PRECONDITION` | 200 `-32053`, `-32055`, `-32065`, `-32098`, `-32099`, and `-32093` with a final code; 402 `-32002` | Nothing to wait for: act on `code` and `reason` (another amount, account cap or wallet), or stop. `FREE_QUOTES_SPENT`: take a quote plan. |
| `ABORTED` | 400 `-32074`, `-32095`; 200 `-32081` … `-32083`, `-32096`, and `-32093` with any other code; 503 `-32056`, `-32058` … `-32064`, `-32066` … `-32073`, `-32075` … `-32080` | This quote is over. Ask for a new quote and call `Swap` with its `quote_id`. Never send the same `quote_id` again. |
| `UNAVAILABLE` | 503 `-32005`, `-32011`, `-32057`, `-32084` … `-32094`, `-32097` | Wait as told, then send the call again. A `Swap` whose quote is over 30 s old needs a new quote. |
| `RESOURCE_EXHAUSTED` | 429 `-32005` | Over a rate or a concurrency limit. Wait as told, and lower your rate. |
| `DEADLINE_EXCEEDED` | 408, 504 | Not answered in time, by the service or by your client's own deadline. Send the call again once, then stop. A `Swap` whose quote is over 30 s old needs a new quote. |
| `OUT_OF_RANGE` | 413 `-32600` | The request message is too large. Send a smaller one. |
| `UNIMPLEMENTED` | 200 `-32601`; 503 `-32011` whose message ends in `not configured` | This address does not serve the call. Check the name, then stop, also when a wait is given. |
| `INTERNAL` | 500, and any server error not named here | Send the call again once, then write to support with the `x-request-id`. |

The final codes of `-32093` are the ones the rules at the top of `references/quote-and-swap.md` call final, and `gasless_out_short`, which needs a larger amount or less slippage.

Wait `retry_after_ms` before you send an `UNAVAILABLE` or `RESOURCE_EXHAUSTED` call again, with the backoff of `references/quote-and-swap-recipe.md` where it is unset, for at most 4 tries. On `ABORTED` wait it, where it is set, before you ask for the new quote. If your client retries by a policy of its own, leave `ABORTED` out of it.

#### Check, then sign

The transaction is the one JSON-RPC builds, and the rules of "Signing, sending and confirming" in `references/quote-and-swap.md` hold: check it before you sign it, and sign it as `user_pubkey` only. Never sign two builds of one swap: a second build is a second swap, so while a signed one can still land, resend its same bytes. The Node.js program below runs the first check, `swapRefusals`; before you sign, run `swapBalanceRefusals` too, as the recipe does.

#### Make a client

Each program quotes 0.01 SOL to USDC and builds the swap for the address in `WALLET`. It signs and sends nothing. The key comes from `CARBIUM_KEY`, and the contract from the copy of `proto/`.

Node.js (`npm i @grpc/grpc-js@1.14.7 @grpc/proto-loader@0.8.1 protobufjs@8.8.1 @carbium/sdk@0.2.17`):

```js
// quotes.mjs
import grpc from "@grpc/grpc-js";
import loader from "@grpc/proto-loader";
import protobuf from "protobufjs";
import { swapRefusals } from "@carbium/sdk";

const FILE = "carbium/quotes/v1/quotes.proto";
const def = loader.loadSync(FILE, { includeDirs: ["proto"], keepCase: true, longs: String, bytes: Buffer });
const { CarbonQuotes } = grpc.loadPackageDefinition(def).carbium.quotes.v1;
const client = new CarbonQuotes("services.carbium.sh:2053", grpc.credentials.createSsl());
const meta = new grpc.Metadata();
const key = process.env.CARBIUM_KEY?.trim();
if (/[^!-~]/.test(key ?? "")) throw new Error("CARBIUM_KEY holds a character no key has"); // grpc-js would print the key
if (key) meta.set("x-token", key);
const call = (method, request) => new Promise((resolve, reject) =>
  client[method](request, meta, { deadline: Date.now() + 10_000 }, (e, answer) => (e ? reject(e) : resolve(answer))));

// The QuoteError in a refusal's details, a google.rpc.Status.
const STATUS = protobuf.parse(`syntax = "proto3";
  message Status { int32 code = 1; string message = 2; repeated Any details = 3; }
  message Any { string type_url = 1; bytes value = 2; }`, { keepCase: true }).root.lookupType("Status");
const QuoteError = protobuf.loadSync("proto/" + FILE).lookupType("carbium.quotes.v1.QuoteError");
const quoteError = (e) => {
  const [raw] = e.metadata?.get("grpc-status-details-bin") ?? [];
  const any = raw && STATUS.decode(raw).details.find((d) => d.type_url.endsWith("/carbium.quotes.v1.QuoteError"));
  return any ? QuoteError.toObject(QuoteError.decode(any.value), { longs: String }) : null;
};

try {
  const q = await call("Quote", {
    src_mint: "So11111111111111111111111111111111111111112",
    dst_mint: "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",
    amount_in: "10000000",
    slippage_bps: 50,
  });
  const s = await call("Swap", { quote_id: q.quote_id, user_pubkey: process.env.WALLET });
  const quote = { srcAmountIn: q.src_amount_in, minAmountOut: q.min_amount_out, inputMint: q.input_mint, outputMint: q.output_mint };
  const why = swapRefusals(s.transaction.toString("base64"), { user: process.env.WALLET, quote });
  console.log("out", q.dest_amount_out, "at least", s.min_amount_out, "transaction", s.transaction.length, "bytes", why.length ? "do not sign: " + why.join("; ") : "check passed");
} catch (e) {
  console.error(grpc.status[e.code] ?? e, e.details ?? "", quoteError(e)); // ABORTED: ask for a new quote
  process.exitCode = 1;
}
client.close();
```

Python (`pip install grpcio==1.86.1 grpcio-tools==1.86.1 grpcio-status==1.86.1`, in an environment without the `carbium` package, since the generated folder has the same name):

```bash
python -m grpc_tools.protoc -Iproto --python_out=. --grpc_python_out=. carbium/quotes/v1/quotes.proto
```

```python
# quotes.py
import os, sys
import grpc
from grpc_status import rpc_status
from carbium.quotes.v1 import quotes_pb2 as pb, quotes_pb2_grpc as rpc

client = rpc.CarbonQuotesStub(grpc.secure_channel("services.carbium.sh:2053", grpc.ssl_channel_credentials()))
key = os.environ.get("CARBIUM_KEY")
meta = (("x-token", key),) if key else ()

try:
    q = client.Quote(pb.QuoteRequest(
        src_mint="So11111111111111111111111111111111111111112",
        dst_mint="EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",
        amount_in=10_000_000,
        slippage_bps=50,
    ), metadata=meta, timeout=10)
    s = client.Swap(pb.SwapRequest(quote_id=q.quote_id, user_pubkey=os.environ["WALLET"]), metadata=meta, timeout=10)
    print("out", q.dest_amount_out, "at least", s.min_amount_out, "transaction", len(s.transaction), "bytes")
except grpc.RpcError as e:
    print(e.code().name, e.details(), file=sys.stderr)  # ABORTED: ask for a new quote
    status = rpc_status.from_call(e)
    for detail in status.details if status else ():
        refusal = pb.QuoteError()
        if detail.Unpack(refusal):
            print(refusal.code, refusal.http_status, refusal.reason, refusal.why, refusal.retry_after_ms, file=sys.stderr)
    sys.exit(1)
```

Go (with `protoc` installed):

```bash
go mod init example
go install google.golang.org/protobuf/cmd/protoc-gen-go@v1.36.12
go install google.golang.org/grpc/cmd/protoc-gen-go-grpc@v1.6.2
MAP=module=example,Mcarbium/quotes/v1/quotes.proto=example/quotes
protoc -Iproto --go_out=. --go_opt=$MAP --go-grpc_out=. --go-grpc_opt=$MAP carbium/quotes/v1/quotes.proto
go get google.golang.org/grpc@v1.85.0 google.golang.org/protobuf@v1.36.12
go mod tidy   # once main.go is there
```

```go
// main.go
package main

import (
	"context"
	"fmt"
	"os"
	"time"

	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials"
	"google.golang.org/grpc/metadata"
	"google.golang.org/grpc/status"
	"google.golang.org/protobuf/proto"

	pb "example/quotes"
)

func main() {
	conn, err := grpc.NewClient("services.carbium.sh:2053", grpc.WithTransportCredentials(credentials.NewTLS(nil)))
	if err != nil {
		stop(err)
	}
	defer conn.Close()
	client := pb.NewCarbonQuotesClient(conn)
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	if key := os.Getenv("CARBIUM_KEY"); key != "" {
		ctx = metadata.AppendToOutgoingContext(ctx, "x-token", key)
	}

	q, err := client.Quote(ctx, &pb.QuoteRequest{
		SrcMint:     "So11111111111111111111111111111111111111112",
		DstMint:     "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",
		AmountIn:    10_000_000,
		SlippageBps: proto.Uint32(50),
	})
	if err != nil {
		stop(err)
	}
	s, err := client.Swap(ctx, &pb.SwapRequest{QuoteId: q.GetQuoteId(), UserPubkey: os.Getenv("WALLET")})
	if err != nil {
		stop(err)
	}
	fmt.Println("out", q.DestAmountOut, "at least", s.MinAmountOut, "transaction", len(s.Transaction), "bytes")
}

func stop(err error) {
	st := status.Convert(err)
	fmt.Fprintln(os.Stderr, st.Code(), st.Message()) // Aborted: ask for a new quote
	for _, d := range st.Details() {
		if e, ok := d.(*pb.QuoteError); ok {
			fmt.Fprintln(os.Stderr, e.Code, e.HttpStatus, e.Reason, e.Why, e.GetRetryAfterMs())
		}
	}
	os.Exit(1)
}
```

