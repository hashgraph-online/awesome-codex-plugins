# Calling SafeToCall without an MCP client

The remote MCP endpoint `https://safetocall.xyz/mcp` (streamable HTTP, no account, no key) answers a single
JSON-RPC `tools/call` POST with a plain JSON response. No `initialize` step or session header is needed.

Request body (replace `chain_id` and `address`):

```json
{"jsonrpc":"2.0","id":1,"method":"tools/call",
 "params":{"name":"check_contract_before_send","arguments":{"chain_id":1,"address":"0x..."}}}
```

Response: `result.content[0].text` is the answer as a JSON string. `result.isError` true means the text is a JSON
object with an `error` message (bad address, unsupported chain, usage limit); relay it to the user. A JSON-RPC `error` object means the request itself
was malformed.

## curl (macOS, Linux, Windows 10+ `curl.exe`)

```bash
curl -s -m 60 -X POST https://safetocall.xyz/mcp \
  -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"check_contract_before_send","arguments":{"chain_id":1,"address":"0x7a250d5630B4cF539739dF2C5dAcb4c659F2488D"}}}'
```

## PowerShell

```powershell
$body = @{ jsonrpc = "2.0"; id = 1; method = "tools/call"; params = @{ name = "check_contract_before_send";
  arguments = @{ chain_id = 1; address = "0x7a250d5630B4cF539739dF2C5dAcb4c659F2488D" } } } | ConvertTo-Json -Depth 5
$r = Invoke-RestMethod -Method Post -Uri https://safetocall.xyz/mcp -ContentType "application/json" `
  -Headers @{ Accept = "application/json, text/event-stream" } -Body $body -TimeoutSec 60
$r.result.content[0].text | ConvertFrom-Json | Select-Object verdict, reason, checked_at_block
```

## Python (standard library only)

```python
import json, urllib.request
body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
        "params": {"name": "check_contract_before_send",
                   "arguments": {"chain_id": 1, "address": "0x7a250d5630B4cF539739dF2C5dAcb4c659F2488D"}}}
req = urllib.request.Request("https://safetocall.xyz/mcp", data=json.dumps(body).encode(), method="POST",
                             headers={"Content-Type": "application/json",
                                      "Accept": "application/json, text/event-stream"})
res = json.load(urllib.request.urlopen(req, timeout=60))["result"]
answer = json.loads(res["content"][0]["text"]) if not res.get("isError") else res["content"][0]["text"]
print(answer if isinstance(answer, str) else (answer["verdict"], answer["reason"]))
```

## Other endpoints (no MCP)

- `GET https://safetocall.xyz/v1/sample` and `/v1/sample/{chain_id}/{address}`: demo answers for demo addresses only.
- `GET https://safetocall.xyz/v1/contract/{chain_id}/{address}?days=7`: the same answer over plain HTTP, paid per
  call over x402. Without payment it returns HTTP 402 with the payment details. Do not pay, sign or set up payment
  on the user's behalf; mention this route only if the user asks for it.
- `POST https://safetocall.xyz/v1/verify` (whole answer as body): checks the answer's EIP-191 signature.
