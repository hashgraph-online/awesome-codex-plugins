# JustRank REST receiver, signature v1

A copy of the English specification of the custom endpoint connection, envelope version `1`, signature version `v1`, taken on 2026-12-13. The live version is at https://justrank.it/docs/rest; if the two differ, the live one wins. The code samples (PHP, Node, Python and the whole receiver) are written for this package and tested with `scripts/send_test.py`.

This connection is the odd one out. With WordPress or Joomla we learn somebody else's API. Here you are the API: you nominate an address, and we deliver every article to it as one signed HTTP request. The receiver can be a controller in your own application, a serverless function, a Make scenario, or an n8n webhook.

This page is a specification rather than a set of instructions to click through. Below you get the exact shape of the request, every body field with its type, the signature scheme in enough detail to verify it, and what we do with every possible response. If you maintain the customer's site, this is all you need.

Field names and JSON keys are given in English, because that is how they look on the wire and how you have to type them in code. Translating them in the prose would send you hunting for a key the body does not contain.

## What this connection is

One request per article. Nothing holds a connection open. When an article is ready we send it to your address and wait for an answer. The only traffic in the other direction is optional: if you give us an article list address (section 7), we fetch the list of your posts from it when the connection is saved and then once a day. Without that address we never call your site at all.

### When this connection is the right choice

- Your site is your own application and you would rather receive the article and decide for yourself how to store and render it.
- Your platform has no usable blog API at all, so there is nothing to connect to the normal way.
- A small piece of glue is enough: something that accepts the article and translates it into whatever you actually run.
- You work in a no-code tool that can accept a webhook, and you want to carry the article onward with your own flow.

Two things this connection does not do, and will not do in this version. It does not read a product catalogue, because there is no catalogue behind a webhook to read. It also never sends drafts: a draft is a promise that nobody sees the text before approval, and we cannot make that promise on somebody else's server, so the status field always says `publish`.

Your receiver is the only place an article lands. We have no other access to your site, we do not log in anywhere, and we hold none of your passwords. The requests described below, the article delivery and, if you switch it on, the read of your post list, are the whole of the contact.

## 1. The address you give us

You give us two required values and one optional one. We keep all of them encrypted, and the secret never appears in a body, a header, or a log line.

### Three values, one of them optional

- **Endpoint URL.** The full address we should send to. It must begin with `https://`. We send to exactly that address, character for character: we never append a path or a parameter of our own.
- **Signing secret.** A shared secret, specific to this connection. Generate at least 32 random bytes. We never transmit it, we only sign with it, and you verify the signature with the same value.
- **Article list URL (optional).** A second `https://` address where you return the list of posts already published on your site. It follows the same rules as the endpoint URL, must sit on the same host as the endpoint or on the domain of your site (a subdomain counts), and is signed with the same secret. You can leave this field empty; section 7 explains what you give up if you do.

You type both values yourself, into our own panel, on the connection form for the custom endpoint: the address in one box, the secret in the other, and the optional article list address in the **Article list URL (optional)** box. It is the same form in either place you meet it: in onboarding, on the **Publish** step, under the **Custom endpoint (REST / webhook)** card, and later under **Sites**, where you open the site and choose **Connect Publishing**.

Pressing **Test and connect** sends the signed `connection.test` request described in section 3, and the connection is saved only once your endpoint has answered it with a 2xx that lists the events it handles under `supports`, at least `article.publish` and `article.update` (section 3). If you gave an article list address, we call that too at the same moment, and the connection is saved only if it answers with a 200 and the correct shape from section 7. Nothing is stored in the dashboard: all values go straight to our writing engine, which keeps them encrypted. If the secret ever leaks, change it on your side and in the form, and the old one stops working on the next delivery.

Once the connection stands, the site page offers a **Send a test article** button. If your receiver declared `article.delete`, that is a real delivery and not a ping: your receiver gets a full `article.publish` envelope carrying one short, clearly labelled article, so within a few minutes you can see at your end that the whole path works, and a few minutes later it gets `article.delete` for the same post, so the test does not stay on your site. If your receiver did not declare deletes, the button only repeats the signed `connection.test` and publishes nothing, because an article we cannot take down must not be left on your site. If you get stuck, write to hello@justrank.it.

### What we check about the address before every request

The address is checked again before every delivery, including the test ping. An address that fails any of these is refused before we open any connection at all, and such a refusal is never retried, because a retry could not fix it.

- The scheme must be exactly `https`. Not `http`, not `ftp`, not `file`. Over plain HTTP the signed article would travel in the clear, so we will not do it even on request.
- The URL must carry no username or password, that is, no `https://user:pass@host/...` form. Authentication is the signature, not the URL.
- The hostname must resolve. We take every `A` and `AAAA` record, and an address given as a literal is checked exactly the same way.
- Every address the name resolves to must be public. We check the resolved addresses rather than the text of the URL, so pointing a public domain at an internal address gets nowhere. If a name answers with several addresses and even one of them is private, the whole destination is refused.

### Refused address ranges

The full lists, as they stand in the code. IPv4 addresses written in IPv6 form, such as `::ffff:127.0.0.1`, are unwrapped and checked as IPv4.

- IPv4: `0.0.0.0/8`, `10.0.0.0/8`, `100.64.0.0/10`, `127.0.0.0/8`, `169.254.0.0/16`, `172.16.0.0/12`, `192.0.0.0/24`, `192.0.2.0/24`, `192.168.0.0/16`, `198.18.0.0/15`, `198.51.100.0/24`, `203.0.113.0/24`, `224.0.0.0/4`, `240.0.0.0/4`
- IPv6: `::/128`, `::1/128`, `fc00::/7`, `fe80::/10`, `ff00::/8`, `2001:db8::/32`, `64:ff9b::/96`

The reason is simple and not theoretical. A person types the endpoint address, and we then fire an authenticated request at it from inside our network. Without this check, pointing a connection at a cloud metadata address or a local database would turn the engine into a tool for looking inside us.

A refused address is always a fatal error, never a retryable one. It is a configuration mistake, and a queue hammering an internal address is exactly what this check exists to prevent.

## 2. The request we send

Always one `POST` to the address you saved, with a JSON body and four signature headers. To that address we never use another method, never send a form or multipart data, and never make more than one request per delivery. The only `GET` in this connection goes to the separate, optional article list address and is described in section 7.

### The shape of the request

```http
POST /articles HTTP/1.1
Host:                hooks.example.com
Content-Type:        application/json
Accept:              application/json
X-Signature-Version: v1
X-Timestamp:         1755859200
X-Nonce:             9f1c3b7e2a4d5061c8f30b9e7a1d2c4b
X-Signature:         2b7d4f9a1c60e8352da4bf07c19e6d8b5a03f2ce74198bd6e0a5c3f28b7d61a4
```

### Headers

| Header | Meaning |
|---|---|
| `Content-Type` | The body is always a single JSON object encoded as UTF-8. We do not escape non-ASCII characters and we do not escape slashes, so accented text and URLs appear in the body literally. |
| `Accept` | We ask for JSON back. This is not a condition of success: a response in another format is accepted, we simply will not find an id in it. The one thing we refuse is an HTML page, because that answer means there is no receiver at the address. |
| `X-Signature-Version` | The version of the signature scheme. Always `v1` today. A different scheme gets a different value, so reject what you do not recognise. |
| `X-Timestamp` | Unix time in seconds, from the moment we computed the signature. |
| `X-Nonce` | Thirty-two hex characters, drawn fresh for every request. We never reuse the value. |
| `X-Signature` | An HMAC-SHA256 written as 64 lowercase hex characters. The signature section explains how it is computed. |

We wait **15 seconds** for a response. No answer within that time counts as a transient failure and we retry. If your receiver has slow work to do, accept the article, answer immediately, and do the rest on a queue.

Give us the final address, not a redirect. We sign the path of the address you saved, so a receiver sitting at a different address after a redirect will compute the signature over a different path and will not confirm it.

Beyond the address, the secret and the optional article list address, this connection has no settings. The timeout, the number of attempts, and the gaps between them are fixed on our side and cannot be changed for an individual site.

## 3. The body

The body is one JSON object. These key names are a public contract, not a detail of our implementation. In version `1` keys may be added, but none will be renamed or removed; if that rule ever has to break, `envelope_version` changes. Write your receiver so that unknown keys are simply ignored.

### An example publish request

```json
{
  "envelope_version": "1",
  "event": "article.publish",
  "id": "0f6f9c22-6f1f-4e2a-9c33-0b1e6d8a9f4e",
  "occurred_at": "2026-08-22T09:15:04+00:00",
  "site": {
    "id": "6a1d3b7e-2c94-4f0a-8e5d-9b3c71f2a486",
    "domain": "sklep.example"
  },
  "remote_id": null,
  "article": {
    "id": "2d7f5e90-8b1c-4a63-9f4e-c0a8d3e17b25",
    "title": "Jak wybrać dobry ekspres do kawy",
    "slug": "jak-wybrac-dobry-ekspres-do-kawy",
    "html": "<h2>Na co patrzeć</h2><p>Ciśnienie ...</p>",
    "excerpt": "Krótkie streszczenie, nadaje się na opis meta.",
    "featured_image_url": "https://images.example/cover",
    "categories": ["porady"],
    "tags": ["ekspres", "kawa", "sprzęt"],
    "canonical_url": "https://sklep.example/jak-wybrac-dobry-ekspres-do-kawy/",
    "published_at": "2026-08-22T09:15:04+00:00",
    "status": "publish"
  }
}
```

### Envelope fields

| Field | Type | Notes |
|---|---|---|
| `envelope_version` | string | Always `"1"` today. |
| `event` | string | One of the four events described below. |
| `id` | string, UUID | The idempotency key for this particular delivery. A retried attempt repeats the same value, so a receiver that remembers it can recognise a duplicate and skip it. |
| `occurred_at` | string, ISO 8601 | The moment we built the message. |
| `site.id` | string | Our identifier for your site. Stable. UUID sent as text. Treat it as text of up to 64 characters, store it in a text column of at least 36 characters, never in a numeric one. |
| `site.domain` | string | The bare hostname: no scheme, no trailing slash, no `www.`, lowercased. |
| `remote_id` | string or null | Always `null` on a publish. On an update or a delete it is the identifier we previously received from you. |
| `article` | object or null | `null` on a connection test and on a delete, and otherwise the object described in the next table. |
| `target` | object, only on a delete | Sent only with `article.delete`: `id` is our identifier of the article (the same value as `article.id` in the publish) and `slug` is its URL segment. Use it when you did not store `remote_id`. `target.id` is a UUID sent as text. Treat it as text of up to 64 characters, store it in a text column of at least 36 characters, never in a numeric one. |

### Article fields

| Field | Type | Notes |
|---|---|---|
| `id` | string | Our identifier for the article, stable for its whole life. This is the one value worth storing against your post. UUID sent as text. Treat it as text of up to 64 characters, store it in a text column of at least 36 characters, never in a numeric one. An article once sent under a number keeps that number. |
| `title` | string | Plain text, no markup. |
| `slug` | string | The URL segment, lowercase and hyphenated. We do not guarantee it is unique on your side, so resolve a clash yourself if you need to. |
| `html` | string | The article body as HTML. Headings are at `h2` and `h3`, and the title is not repeated inside. Sanitize it before rendering, as you would any HTML from outside. |
| `excerpt` | string | One or two sentences of plain text. Suitable as a meta description. |
| `featured_image_url` | string or null | An absolute `https` URL to the cover image, or `null` if the article has none. |
| `categories` | array of strings | Category names, not identifiers. Usually one entry, sometimes an empty list. |
| `tags` | array of strings | Keyword tags, de-duplicated and trimmed. May be empty. |
| `canonical_url` | string or null | Where the article is meant to live on your domain. Use it as `rel="canonical"` if you also render the post elsewhere. |
| `published_at` | string, ISO 8601 | The intended publication moment. |
| `status` | string | Always `"publish"`. This connection never sends a draft, because we cannot check whether your receiver would really hide one. |

### The four events

The `event` field says what you should do. These are the only four values we send.

| Event | article field | remote_id field | What you should do |
|---|---|---|---|
| `article.publish` | object | null | Create the post. |
| `article.update` | object | your identifier | Update the post with that identifier. If it is gone, create it again. |
| `connection.test` | null | null | Create nothing. Verify the signature and answer with a 2xx that lists the events you handle under supports. |
| `article.delete` | null | your identifier | Remove the post with that identifier and answer 2xx with {"deleted": true}. If it is already gone, answer 404 or 410. |

The `connection.test` event is what the **Test and connect** button in our panel sends. A receiver that turns it into a post will produce an empty article every time somebody checks their settings. This is the most common mistake when writing a receiver, so handle this event before you handle anything else.

### What the Test and connect button sends

This is the whole of it: the same four headers, signed with the same secret over the same canonical string, and a body with `article` and `remote_id` both `null`. It carries no article, so you can recognise it by the `event` field alone, before you touch anything else in the body. The answer is described just below.

```json
{
  "envelope_version": "1",
  "event": "connection.test",
  "id": "3c8a1f04-9d2b-4c17-8f5a-71e0c6b4a29d",
  "occurred_at": "2026-08-22T09:14:58+00:00",
  "site": {
    "id": "6a1d3b7e-2c94-4f0a-8e5d-9b3c71f2a486",
    "domain": "sklep.example"
  },
  "remote_id": null,
  "article": null
}
```

### What you answer to connection.test

A 2xx and a JSON object whose `supports` field lists the events your receiver really handles. `article.publish` and `article.update` are required: without them we do not accept the connection, because a receiver that can only create would answer a correction with a second post, a duplicate on your site. `article.delete` is optional: with it the **Send a test article** button publishes a real test article and removes it again, without it the button only sends this ping. An answer with no `supports` list, an empty list, or no JSON at all means "I declare nothing" to us, and the connection test fails. Unknown names are ignored. We read the list on every connection test.

```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "ok": true,
  "supports": ["article.publish", "article.update", "article.delete"]
}
```

### What a delete looks like

Today we send `article.delete` for one thing only: the test article from the **Send a test article** button, a few minutes after it was published, so that the test does not stay on your site. Only a receiver that declared `article.delete` in its answer to `connection.test` ever gets it. Find the post by `remote_id`, the identifier you gave us when you created it, or by `target.id` if you did not keep that. Remove it and answer with a 2xx and the JSON body `{"deleted": true}`. If the post is already gone, answer `404` or `410` and we treat that as done. Any other 2xx, including an empty one, reads as "not deleted": our team then deals with it, and you are given no task. A retried delivery repeats the same `id`, so a second attempt should end in 404 or in the same `{"deleted": true}`, never in an error.

```json
{
  "envelope_version": "1",
  "event": "article.delete",
  "id": "7b2e4d10-3c5a-4f8e-a1d2-5e9f0c3b6a71",
  "occurred_at": "2026-08-22T09:21:40+00:00",
  "site": {
    "id": "6a1d3b7e-2c94-4f0a-8e5d-9b3c71f2a486",
    "domain": "sklep.example"
  },
  "remote_id": "5531",
  "article": null,
  "target": {
    "id": "9c4a1b68-5d2e-4f37-b8a0-3e6d7c1f4a92",
    "slug": "artykul-testowy-justrank-it"
  }
}
```

## 4. How to verify the signature

We sign the method, the path, and a hash of the body, not just the time. That means a captured request cannot be replayed with the article swapped out. A signature nobody can check is a signature people ignore, so everything you need to compute it yourself is below.

### The canonical string

Six lines joined with a single newline character. No trailing newline.

```
v1
1755859200
9f1c3b7e2a4d5061c8f30b9e7a1d2c4b
POST
/articles
c1ba0d4b0e8f3a72d95e64b810cf27a3e0d5946bf1c83ea27d604b9f5138ace6
```

### Where each line comes from

- Line one is the literal value of the `X-Signature-Version` header, always `v1` today.
- Line two is the literal value of the `X-Timestamp` header.
- Line three is the literal value of the `X-Nonce` header.
- Line four is the method in uppercase: `POST` for every article delivery and `GET` when reading the article list from section 7.
- Line five is **the path only** of your address: no scheme, no host, no query, with a leading slash. For `https://hooks.example.com/articles` it is `/articles`. If the address has no path at all, it is `/`.
- The query string after the question mark is not part of the signature. If your address carries parameters we will send them normally, but they are not covered by the signature, so do not rest anything security-relevant on them.
- Line six is the SHA-256 of **the raw bytes of the body**, written as lowercase hex. Do not parse the JSON and re-encode it before hashing: key order and escaping would change and the hash would stop matching.

### The formula

```
canonical = "v1" + "\n"
          + X-Timestamp + "\n"
          + X-Nonce + "\n"
          + "POST" + "\n"          // "GET" for the article list, section 7
          + path + "\n"
          + sha256_hex(raw_body)

X-Signature = hmac_sha256_hex(secret, canonical)
```

### What your receiver must check

Five checks. The first four are cheap; the fifth is the one that most often gets done wrong.

1. All four signature headers are present. A missing one is a refusal.
1. `X-Signature-Version` is `v1`. Reject a version you do not know rather than guessing.
1. The gap between `X-Timestamp` and your own clock is no more than **300 seconds** in either direction.
1. `X-Nonce` has not been seen before. Keep spent values for **600 seconds**; a repeat inside that window is a replay attempt.
1. Compare the signature you computed with the one you received in **constant time**, using something like `hash_equals`, `crypto.timingSafeEqual`, or `hmac.compare_digest`. Never an ordinary comparison.

When any check fails, answer with `401` and do not explain which one it was. We will then show the customer a sentence about a mismatched secret, and we will not retry the delivery.

### Verifying in PHP

```php
function signature_ok(string $raw, array $server, string $method, string $path, string $secret): bool
{
    $version = $server['HTTP_X_SIGNATURE_VERSION'] ?? '';
    $timestamp = $server['HTTP_X_TIMESTAMP'] ?? '';
    $nonce = $server['HTTP_X_NONCE'] ?? '';

    if ($version !== 'v1' || $nonce === '' || !ctype_digit($timestamp) || abs(time() - (int) $timestamp) > 300) {
        return false;
    }
    $canonical = implode("\n", [$version, $timestamp, $nonce, $method, $path, hash('sha256', $raw)]);

    return hash_equals(hash_hmac('sha256', $canonical, $secret), $server['HTTP_X_SIGNATURE'] ?? '');
}
// Then refuse a nonce you have seen in the last 600 seconds.
```

### Verifying in Node

```js
import { createHash, createHmac, timingSafeEqual } from 'node:crypto'

// rawBody: Buffer of the unparsed body. header: (name) => string or null.
export function signatureOk(rawBody, header, method, path, secret) {
  const version = header('x-signature-version')
  const timestamp = header('x-timestamp') ?? ''
  const nonce = header('x-nonce')
  if (version !== 'v1' || !nonce || !/^\d+$/.test(timestamp)) return false
  if (Math.abs(Date.now() / 1000 - Number(timestamp)) > 300) return false

  const bodyHash = createHash('sha256').update(rawBody).digest('hex')
  const canonical = [version, timestamp, nonce, method, path, bodyHash].join('\n')
  const expected = Buffer.from(createHmac('sha256', secret).update(canonical).digest('hex'))
  const given = Buffer.from(header('x-signature') ?? '')
  return given.length === expected.length && timingSafeEqual(expected, given)
}
// Then refuse a nonce you have seen in the last 600 seconds (a shared store, not process memory).
```

The body variable must hold the raw, unparsed bytes. In Express you get them with `express.json({ verify: (req, res, buf) => { req.rawBody = buf } })`.

### Verifying in Python

```python
import hashlib
import hmac
import time


def signature_ok(raw_body: bytes, headers, method: str, path: str, secret: str) -> bool:
    version = headers.get("X-Signature-Version", "")
    timestamp = headers.get("X-Timestamp", "")
    nonce = headers.get("X-Nonce", "")
    if version != "v1" or not nonce or not timestamp.isdigit():
        return False
    if abs(time.time() - int(timestamp)) > 300:
        return False
    canonical = "\n".join([version, timestamp, nonce, method, path, hashlib.sha256(raw_body).hexdigest()])
    expected = hmac.new(secret.encode(), canonical.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.encode(), headers.get("X-Signature", "").encode())
# Then refuse a nonce you have seen in the last 600 seconds.
```

### Make, Zapier and n8n

These tools are reluctant to hand over the raw request body, and their own HMAC steps are awkward. You have two sensible routes.

- **The better one.** Put a small function in front of the scenario, on Cloudflare Workers or as a serverless function, which verifies the signature and only then forwards the already-trusted JSON.
- **Acceptable.** Point the connection at a webhook address long and random enough that nobody could guess it, and treat that as the only protection. You then lose replay protection and any certainty that the body was not swapped. Say that out loud to yourself before you choose it.

## 5. The response we expect

We read your response in two steps: first we decide whether the delivery succeeded, then we look in it for the identifier of the post.

We count **any code in the 2xx range** as success, and nothing else. An empty response with a 200, a short text such as `OK` and any JSON are a complete success. **The one exception is an HTML page:** if the response carries `Content-Type: text/html` or its body starts with `<!doctype html` or `<html`, the address is an ordinary web page (usually a home page, which answers any POST with a 200), not a receiver. The connection test then fails, a delivery fails without retries, the connection is marked broken, and finished articles wait until a test passes again. For `connection.test` a 2xx alone is not enough: the answer must also list the events you handle under `supports` (section 3).

### How to hand us the post identifier

On a publish, answer with a JSON object carrying your own identifier for the post you created. That identifier is what comes back to you in `remote_id` when the article has to be corrected.

We look in turn at the keys `id`, `remote_id`, `post_id`, `data.id`, and `data.remote_id`, and take the first value that is a non-empty string or an integer.

If we find none of them, we remember **our own `article.id`** as the remote identifier, the same value you already received in the body. This is deliberate, so that a bare 200 from a no-code tool still works.

That has one consequence, and it is worth understanding immediately. If you create the post under your own identifier and do not hand it back, updates will arrive keyed by our article identifier rather than yours. So either return your identifier on every publish, or store ours.

### The post address: the url field

Next to the identifier, return a `url` key with the address of the post you just created or corrected. This field now matters a lot: we store that address and link to it from later articles (internal linking between posts), and we also use it as the canonical address. From the addresses you return we also learn the address pattern of your site.

- It must be the **final, public address of the post**, the one a reader sees and Google indexes. Not an API address, not a preview, not an admin address, and not an address that only redirects.
- A full absolute address with scheme and domain, for example `https://shop.example/blog/how-to-choose-an-espresso-machine/`.
- The same on every correction. If the post address changes, return the new one on the next update, because the old one would otherwise remain in links from other articles.

The 2xx code alone still decides success, so a response without `url` is not an error. Without it, though, we do not know the real address of the post and cannot reliably link to it from your later articles.

```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "id": "8821",
  "url": "https://sklep.example/jak-wybrac-dobry-ekspres-do-kawy/"
}
```

### The shape that does not break

The safest receiver is idempotent: it looks the post up by key, updates it when it exists, and creates it when it does not. In that shape a retried delivery makes no duplicate, and an update does not get lost because somebody deleted the post by hand.

### The recommended flow

```
key = remote_id or article.id

find post where external_id = key
    found     -> update it
    not found -> create it, external_id = key
```

### A whole receiver, in plain PHP

Every rule on this page in one file with no framework and no dependencies (PHP 8.1+ with the `dom` extension). It stores posts in a JSON file and shows each one at its public address. Keep the delivery logic and replace `state()` with your database. Save it as `receiver.php`; to try it locally:

```sh
JUSTRANK_SECRET=local-test BLOG_BASE_URL=http://127.0.0.1:8787 php -S 127.0.0.1:8787 receiver.php
python3 <skill-dir>/scripts/send_test.py --secret local-test \
  --url http://127.0.0.1:8787/articles --articles-url http://127.0.0.1:8787/posts
```

On a web server, route `/articles`, `/posts` and `/blog/*` to this file. If a proxy rewrites paths, sign check against the public path of the address you saved, not the internal one.

```php
<?php
// JustRank REST receiver in one file: POST /articles, GET /posts, GET /blog/{slug}.
// Settings come from the environment: JUSTRANK_SECRET, BLOG_BASE_URL (public address
// of the site) and BLOG_DATA (a writable directory outside the web root).

$secret = getenv('JUSTRANK_SECRET') ?: exit(http_response_code(500));
$base = rtrim(getenv('BLOG_BASE_URL') ?: 'https://example.com', '/');
$dir = getenv('BLOG_DATA') ?: dirname(__DIR__) . '/blog-data';
is_dir($dir) || mkdir($dir, 0700, true);

$method = $_SERVER['REQUEST_METHOD'];
$path = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH) ?: '/';
$raw = file_get_contents('php://input');   // the exact bytes that were signed

function reply(int $status, ?array $json = null): never
{
    http_response_code($status);
    header('Content-Type: application/json');   // PHP would default to text/html
    if ($json !== null) {
        echo json_encode($json, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
    }
    exit;
}

// Read, change and save the whole state under one lock. Swap for your database.
function state(string $dir, callable $change): mixed
{
    $file = fopen("$dir/state.json", 'c+');
    flock($file, LOCK_EX);
    $state = json_decode(stream_get_contents($file), true)
        ?: ['nonces' => [], 'deliveries' => [], 'posts' => []];
    $result = $change($state);
    ftruncate($file, 0);
    rewind($file);
    fwrite($file, json_encode($state));
    fclose($file);
    return $result;
}

function verify(string $secret, string $dir, string $method, string $path, string $raw): void
{
    $version = $_SERVER['HTTP_X_SIGNATURE_VERSION'] ?? '';
    $timestamp = $_SERVER['HTTP_X_TIMESTAMP'] ?? '';
    $nonce = $_SERVER['HTTP_X_NONCE'] ?? '';
    $signature = $_SERVER['HTTP_X_SIGNATURE'] ?? '';

    if ($version !== 'v1' || $nonce === '' || !ctype_digit($timestamp)
        || abs(time() - (int) $timestamp) > 300) {
        reply(401);   // never say which check failed
    }
    $canonical = implode("\n", [$version, $timestamp, $nonce, $method, $path, hash('sha256', $raw)]);
    if (!hash_equals(hash_hmac('sha256', $canonical, $secret), $signature)) {
        reply(401);
    }
    $fresh = state($dir, function (array &$state) use ($nonce) {
        $state['nonces'] = array_filter($state['nonces'], fn ($expires) => $expires > time());
        if (isset($state['nonces'][$nonce])) {
            return false;
        }
        $state['nonces'][$nonce] = time() + 600;
        return true;
    });
    $fresh || reply(401);
}

// Keep a short list of tags and attributes, drop everything else.
function sanitize(string $html): string
{
    $allowed = [
        'h2' => [], 'h3' => [], 'h4' => [], 'p' => [], 'ul' => [], 'ol' => [], 'li' => [], 'strong' => [],
        'em' => [], 'b' => [], 'i' => [], 'br' => [], 'hr' => [], 'blockquote' => [], 'code' => [], 'pre' => [],
        'a' => ['href', 'title', 'rel'], 'img' => ['src', 'alt', 'width', 'height'], 'figure' => [],
        'figcaption' => [], 'table' => [], 'thead' => [], 'tbody' => [], 'tr' => [], 'th' => [], 'td' => [],
    ];
    $doc = new DOMDocument();
    $doc->loadHTML('<?xml encoding="utf-8"?><div>' . $html . '</div>', LIBXML_NOERROR);
    $root = $doc->getElementsByTagName('div')->item(0);
    foreach (array_reverse(iterator_to_array($root->getElementsByTagName('*'))) as $node) {
        $tag = strtolower($node->nodeName);
        if (in_array($tag, ['script', 'style', 'iframe', 'object', 'template'], true)) {
            $node->parentNode->removeChild($node);
            continue;
        }
        if (!isset($allowed[$tag])) {
            while ($node->firstChild) {
                $node->parentNode->insertBefore($node->firstChild, $node);
            }
            $node->parentNode->removeChild($node);
            continue;
        }
        foreach (iterator_to_array($node->attributes) as $attribute) {
            $unsafeUrl = in_array($attribute->name, ['href', 'src'], true)
                && !preg_match('~^(https?://|mailto:|/|#)~i', trim($attribute->value));
            if (!in_array($attribute->name, $allowed[$tag], true) || $unsafeUrl) {
                $node->removeAttribute($attribute->name);
            }
        }
    }
    return implode('', array_map(fn ($child) => $doc->saveHTML($child), iterator_to_array($root->childNodes)));
}

if ($method === 'POST' && $path === '/articles') {
    verify($secret, $dir, 'POST', $path, $raw);
    $envelope = json_decode($raw, true);
    $event = $envelope['event'] ?? '';

    if ($event === 'connection.test') {   // first, and it creates nothing
        reply(200, ['ok' => true, 'supports' => ['article.publish', 'article.update', 'article.delete']]);
    }

    if ($event === 'article.delete') {
        $key = (string) ($envelope['remote_id'] ?? $envelope['target']['id'] ?? '');
        $deleted = state($dir, function (array &$state) use ($key) {
            $found = isset($state['posts'][$key]);
            unset($state['posts'][$key]);
            return $found;
        });
        $deleted ? reply(200, ['deleted' => true]) : reply(404);
    }

    if (($event !== 'article.publish' && $event !== 'article.update') || !is_array($envelope['article'] ?? null)) {
        reply(422, ['error' => 'unsupported event or missing article']);
    }

    $answer = state($dir, function (array &$state) use ($envelope, $base) {
        $delivery = (string) $envelope['id'];
        if (isset($state['deliveries'][$delivery])) {
            return $state['deliveries'][$delivery];   // a retry: same answer, nothing new
        }
        $article = $envelope['article'];
        $key = (string) ($envelope['remote_id'] ?? $article['id']);
        $slug = $state['posts'][$key]['slug'] ?? null;
        if ($slug === null) {
            $slug = trim(preg_replace('~[^a-z0-9]+~', '-', strtolower($article['slug'])), '-') ?: 'post';
            if (in_array($slug, array_column($state['posts'], 'slug'), true)) {
                $slug .= '-' . substr(hash('sha256', $key), 0, 6);
            }
        }
        $url = "$base/blog/$slug/";
        $state['posts'][$key] = [
            'id' => $key, 'slug' => $slug, 'url' => $url,
            'title' => $article['title'], 'excerpt' => $article['excerpt'] ?? '',
            'html' => sanitize($article['html']), 'image' => $article['featured_image_url'] ?? null,
            'categories' => $article['categories'] ?? [], 'keywords' => $article['tags'] ?? [],
            'published_at' => $state['posts'][$key]['published_at'] ?? $article['published_at'],
            'updated_at' => $envelope['occurred_at'],
        ];
        return $state['deliveries'][$delivery] = ['id' => $key, 'url' => $url];
    });
    reply(200, $answer);
}

if ($method === 'GET' && $path === '/posts') {
    verify($secret, $dir, 'GET', $path, '');
    $posts = state($dir, fn (array &$state) => array_values($state['posts']));
    usort($posts, fn ($a, $b) => strcmp($b['published_at'], $a['published_at']));
    $page = max(1, (int) ($_GET['page'] ?? 1));
    $size = min(100, max(1, (int) ($_GET['per_page'] ?? 100)));
    $rows = array_map(fn ($post) => [
        'id' => $post['id'], 'url' => $post['url'], 'title' => $post['title'],
        'published_at' => $post['published_at'], 'excerpt' => $post['excerpt'], 'keywords' => $post['keywords'],
    ], array_slice($posts, ($page - 1) * $size, $size));
    reply(200, ['articles' => $rows, 'next_page' => $page * $size < count($posts) ? $page + 1 : null]);
}

if ($method === 'GET' && preg_match('~^/blog/([a-z0-9-]+)/?$~', $path, $match)) {
    $posts = state($dir, fn (array &$state) => array_column($state['posts'], null, 'slug'));
    $post = $posts[$match[1]] ?? null;
    if ($post === null) {
        http_response_code(404);
        exit('Not found');
    }
    $e = fn (?string $text) => htmlspecialchars((string) $text, ENT_QUOTES);
    $schema = json_encode(array_filter([
        '@context' => 'https://schema.org', '@type' => 'Article', 'headline' => $post['title'],
        'description' => $post['excerpt'], 'image' => $post['image'], 'mainEntityOfPage' => $post['url'],
        'datePublished' => $post['published_at'], 'dateModified' => $post['updated_at'],
    ]), JSON_HEX_TAG | JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
    header('Content-Type: text/html; charset=utf-8');
    echo "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>{$e($post['title'])}</title>",
        "<meta name=\"description\" content=\"{$e($post['excerpt'])}\">",
        "<link rel=\"canonical\" href=\"{$e($post['url'])}\">",
        "<meta property=\"og:type\" content=\"article\"><meta property=\"og:title\" content=\"{$e($post['title'])}\">",
        "<meta property=\"og:url\" content=\"{$e($post['url'])}\">",
        $post['image'] ? "<meta property=\"og:image\" content=\"{$e($post['image'])}\">" : '',
        "<script type=\"application/ld+json\">$schema</script></head>",
        "<body><article><h1>{$e($post['title'])}</h1>{$post['html']}</article></body></html>";
    exit;
}

http_response_code(404);
```

## 6. What we do with each failure

Your response decides whether the article goes back on the queue or gets marked undelivered. The distinction really matters here and is not worth guessing at.

| Response | What we do |
|---|---|
| 2xx | Success. We record the post identifier and stop. |
| 401, 403 | Fatal. **We do not retry.** The customer sees a sentence about a rejected signature and a request to check that both sides hold the same secret. |
| 404 | Fatal. We do not retry. The customer sees a request to check the address. |
| 429 | Fatal. **We do not retry, despite what the code suggests.** This delivery is lost. If you have to limit our rate, it is better to accept the request with a 2xx and slow down on your own queue. |
| other 4xx | Fatal. We do not retry, because repeating the same request would give the same result. |
| 500-599 | Transient. We retry with a growing gap. |
| timeout, connection reset | Transient. We retry exactly as for a server error. |
| address refused | Fatal, and without a request being sent at all. The address failed the checks described in the first section. |

### The retry schedule

A transient failure is attempted **at most five times**. After the first failed attempt the gaps are, in order:

1 minute, 5 minutes, 15 minutes, 30 minutes.

The last attempt therefore falls roughly fifty minutes after the first. If that one fails too, the article is marked undelivered and waits for a human.

A fatal error gets no further attempt. It stops the article immediately, because retrying a rejected signature or a wrong address would only burn the attempts and fix nothing.

When you refuse a delivery we record the response code and **the first 500 characters** of its body. If you want support to be able to help you quickly, fit a short, specific reason for the refusal in there. We do not need a stack trace from your framework.

## 7. The list of your articles (optional)

This is the only optional part of this connection. If you expose a second address that returns the list of posts already published on your site, we will read it. We write nothing there and change nothing: it is read only.

### Why your customer wants it

- **Internal linking.** New articles can link to the posts you already have, not only to the ones we delivered. Links between texts on one topic help Google understand the site and pass traffic to older posts.
- **No cannibalisation.** We see what you already write about, so we do not plan topics and phrases your posts already cover. A new article then does not compete with an old one for the same Google query, and two similar texts do not take positions from each other.

Without this address everything works the same: we publish, correct and link. Both things above are then limited to the posts we delivered ourselves, because we know nothing about the rest of your site.

### The request we send

A plain `GET` to the address you gave, with two query parameters: `page` (the page number, from 1) and `per_page` (always 100 today). There is no body. The signature headers are the same four as for a publish.

```http
GET /posts?page=1&per_page=100 HTTP/1.1
Host:                hooks.example.com
Accept:              application/json
X-Signature-Version: v1
X-Timestamp:         1755859200
X-Nonce:             4d0e8b2a7c1f9e3605b8d2a4c7f1e09b
X-Signature:         8e3a1c5f07b92d64e1a8c3f5b0d7924e6a1c8f3b5d09e27a4c6f1b83d5e0a279
```

### Signing the GET request

The same scheme, the same secret, the same 300 second window, and the same rule that `X-Nonce` must not repeat within 600 seconds. Three lines of the canonical string differ:

- Line four is `GET`.
- Line five is just the path of the list address, **without the query**. The `page` and `per_page` parameters are not signed.
- Line six is the SHA-256 of an **empty body**, that is, of the empty string. That value is always the same and is shown in the example below.

```
v1
1755859200
4d0e8b2a7c1f9e3605b8d2a4c7f1e09b
GET
/posts
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
```

### The response we expect

A `200` and one JSON object with two keys: `articles`, the list of posts on this page, and `next_page`, the number of the next page, or `null` if this is the last one.

```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "articles": [
    {
      "id": "8821",
      "url": "https://sklep.example/jak-wybrac-dobry-ekspres-do-kawy/",
      "title": "Jak wybrać dobry ekspres do kawy",
      "published_at": "2026-08-22T09:15:04+00:00",
      "excerpt": "Krótkie streszczenie wpisu.",
      "keywords": ["ekspres do kawy", "jaki ekspres wybrać"]
    },
    {
      "id": "8790",
      "url": "https://sklep.example/czyszczenie-ekspresu/",
      "title": "Jak wyczyścić ekspres ciśnieniowy",
      "published_at": null,
      "excerpt": null,
      "keywords": null
    }
  ],
  "next_page": 2
}
```

### Fields of a post in the list

| Field | Type | Notes |
|---|---|---|
| `id` | string | Your identifier for the post. Required. |
| `url` | string, https URL | The final, public address of the post, full and absolute, just like the `url` field in section 5. This is the address we will link to. Required. |
| `title` | string | The post title, plain text. Required. |
| `published_at` | ISO 8601 string or null | When the post was published. |
| `excerpt` | string or null | A short description of the post, plain text. It helps us understand what the post is about. |
| `keywords` | list of strings or null | The phrases the post targets, if you know them. The more precise they are, the better we avoid topics you already cover. |
| `next_page` | integer or null | A field of the whole response, not of a post. The page number to ask for next, or `null` on the last page. |

### Pagination

We start at `page=1` and follow `next_page` until we get `null`. We read **at most 20 pages**, and at most 1000 posts go into the inventory of your site; further pages are not fetched. So return posts newest first. Return only posts that are published and publicly visible: no drafts, no posts scheduled for later, and no pages you do not want linked.

A row that lacks a required field, or has a field of the wrong type, is skipped, and we keep reading the rest of the page. One broken post does not spoil the whole list, but it will not make it into our index either.

### When we call it

First when the connection is saved, together with the test from section 3. Then once a day.

### What we do on an error

**When the connection is saved**, any response other than a `200`, a response that is not JSON, or JSON without an `articles` list and a `next_page` key stops the save. The form then shows a message, and you fix the address or the receiver and try again, or leave the field empty.

**On the daily read**, an error stops nothing. Publishing carries on as normal, and we try again the next day.

## What we do with images

We send no files. The entire delivery is one JSON request; it never contains multipart data or an image encoded into the body, and we never upload anything into your media library.

The cover image arrives as `featured_image_url`, an absolute `https` URL, or as `null` if the article has none.

Images inside the body stay where they were: ordinary tags in the `html` field, with addresses pointing outside your site.

We recommend copying the images into your own storage on receipt and rewriting the addresses to your own. We do not promise those addresses will work forever, and an article with empty rectangles where the pictures were looks worse than an article with no pictures.

## What we do, and what we never do

### What we do

- We send every article as one `POST` to the address you saved.
- If you give an article list address, we read it with a signed `GET` when the connection is saved and once a day, and write nothing there.
- We sign every request, the test one included, with the same scheme and the same secret.
- We check the address before every request and refuse to send to an internal one.
- We store the post identifier you hand back and return it with every correction.
- We retry the delivery when your server is briefly unresponsive.
- We send a signed ping that creates nothing when the customer tests the connection.

### What we never do

- We do not read a product catalogue. There is no catalogue behind a webhook, so this connection publishes articles and at most reads the list of your posts.
- We do not send drafts. The status field always says `publish`, because we cannot guarantee your receiver would hide one.
- We do not upload files and we do not send multipart data.
- We do not connect over plain HTTP, not even when explicitly asked.
- We send nothing to an address on an internal network, nor to a domain that points at one.
- We delete nothing on your side that we did not publish ourselves. The only delete we ever ask for is our own test article, and only when your receiver declared `article.delete`.
- We do not send the secret in a body or a header, and we do not write it to logs.

## When something does not work

The sentences in the left column are what the customer sees in the panel. On the right is what actually happened, and what to do about it on the receiver side.

| Symptom | Cause and what to do |
|---|---|
| This connection has no destination address. | The address field is empty, so there is nowhere to send the request and we send none. Fill in the endpoint URL and save the connection again. |
| This connection has no signing secret. | Without a secret we cannot compute a signature and your receiver would have nothing to verify us with, so we send nothing. Generate a secret and save the same value on both sides. |
| The address must be an https address. | The address given does not begin with `https://`. Over plain HTTP the signed article would travel in the clear. This is not a limit we lift on request. |
| Remove the username and password from the address. | The address carries a `user:pass@host` form. Authentication is the signature, not the address. If your receiver sits behind basic auth, take it off this path and rely on the signature. |
| That hostname does not resolve. | DNS returned no address for it. Check the name for a typo and check that the zone is published. A freshly added name can take a while to be visible everywhere. |
| That address leads into an internal network. | The name resolved to an address in a refused range. This also happens when a public domain has one record pointing inward: one such address among several is enough to refuse the whole destination. Expose the receiver at a publicly reachable address. |
| Your endpoint rejected our signature. | You answered with a 401 or a 403. The usual causes are a different secret on one side, hashing a body that was already parsed and re-encoded, or signing the full address instead of the path alone. Check them in that order. |
| Your endpoint answered with a 404. | Nothing is listening at that path. Check the address, and in particular check that the route accepts `POST`, because a route defined only for `GET` produces exactly this code in many frameworks. |
| There is an ordinary web page at this address, not an article receiver. | The response had a 2xx code but was an HTML page. That is how a home page or any other page of a site answers: it accepts the POST, ignores it and returns its own HTML, so the article goes nowhere. Enter the endpoint address from your receiver documentation, and if your site runs on WordPress or another supported CMS, connect it directly instead of a custom endpoint. |
| Your endpoint answered our test message without a "supports" list. | The receiver answers `connection.test` with a bare 2xx, like every receiver written before the declaration existed. Add `{"ok": true, "supports": ["article.publish", "article.update"]}` to the answer, and `article.delete` too if you handle it. List only what the receiver really does. |
| Your endpoint does not declare article.update. | Without updates every correction to a published article would add a second post on your side instead of changing the first one, and duplicates cost rankings in Google. Handle `article.update` as section 3 describes (find the post by `remote_id` and update it) and add it to the `supports` list. |
| Your endpoint asked us to slow down. | You answered with a 429. This delivery is lost, because we do not retry that code. If you have to throttle us, accept the request with a 2xx and slow down on your own queue. |
| Your endpoint answered with a server error. | A code in the 5xx range. We treat that as a transient failure and retry with a growing gap, so a one-off hiccup costs nothing. If it repeats on every attempt, look in your own log. |
| We could not reach that address in time. | You did not answer within 15 seconds, or the connection dropped part-way. We retry. If it happens constantly, the receiver is doing too much inside the request: accept the article, answer immediately, and move the rest onto a queue. |
| Your endpoint rejected the article with some other code. | Any other non-2xx code is treated as a fatal refusal. We give the number in the message, and our log holds the first 500 characters of your response, so a short reason in the body speeds up a support conversation enormously. |
| An empty post appears after every connection test. | The receiver is treating the `connection.test` event as a publish. In that event the `article` field is empty. Verify the signature, create nothing, and answer with a 2xx. |
| The same article shows up several times on my side. | The receiver creates a new post on every delivery. Store the envelope's `id` key and skip repeats, and key your posts on `article.id` or hand us your own identifier on every publish. |
| Updates arrive with an identifier I do not recognise. | You did not hand back your own identifier on publish, so we remembered ours and that is what we return in `remote_id`. Either start returning your identifier, or store ours against the post. |
| The article appeared without a picture. | We do not upload files. The cover image is a URL in `featured_image_url`, and pictures inside the text are ordinary tags in the `html` field. It is the receiver that decides whether to fetch them and store them locally. |
| There is no product sync. | This is not a fault. There is no catalogue behind a webhook to read, so we do not offer product sync with this connection. The optional article list address from section 7 is about posts, not products. |

## Receiver checklist

Walk through this before the first publish. Each point matches one thing that tends to break silently.

- [ ] You read the raw request body before any parsing and hash exactly those bytes.
- [ ] You reject a missing or unknown `X-Signature-Version`.
- [ ] You reject a timestamp more than 300 seconds away.
- [ ] You keep spent `X-Nonce` values for 600 seconds and reject a repeat.
- [ ] You compare signatures with a constant-time function.
- [ ] You answer `connection.test` with a 2xx, create nothing, and list the events you handle under `supports`, at least `article.publish` and `article.update`.
- [ ] You key posts on `article.id`, or hand us your own identifier on every publish.
- [ ] You store `site.id`, `article.id` and `target.id` as text (a column of at least 36 characters, never a numeric one), because they are UUIDs; an article once sent under a number keeps that number.
- [ ] You skip a delivery whose `id` key you have already processed.
- [ ] You ignore unknown keys, so that a future added field breaks nothing.
- [ ] You sanitize the `html` field before rendering it.
- [ ] You answer in under 15 seconds and move slow work onto a queue.
- [ ] Your certificate is valid and the chain is complete, because we connect over https only.
- [ ] In the response to a publish and a correction you return `url`, the final, public address of the post.

### If you expose the article list (optional)

- [ ] The list address accepts `GET` and answers with a `200`.
- [ ] You verify the signature over the method `GET`, the path without the query and the hash of an empty body, with the same time window and the same nonce check.
- [ ] You return an object with an `articles` list and a `next_page` key, and every post has at least `id`, `url` and `title`.
- [ ] You honour `page` and `per_page`, return `next_page: null` on the last page, and order posts newest first.
- [ ] The list holds only published, publicly visible posts, with their final addresses.
