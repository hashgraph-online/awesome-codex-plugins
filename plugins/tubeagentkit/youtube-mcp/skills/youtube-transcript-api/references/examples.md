# Code examples

## Python

```python
import os
import time
import requests

BASE = "https://getyoutubetranscript.com/api/v1"
HEADERS = {"Authorization": f"Bearer {os.environ['YOUTUBE_TRANSCRIPT_API_KEY']}"}

def get(path, **params):
    for attempt in range(5):
        r = requests.get(f"{BASE}{path}", headers=HEADERS, params=params, timeout=60)
        body = r.json()
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(2 ** attempt)
            continue
        if not body.get("success"):
            raise RuntimeError(f"{body.get('code')}: {body.get('message')}")
        return body["data"]
    raise RuntimeError("gave up after retries")

def playlist_transcripts(playlist_id):
    page = get("/playlist", list=playlist_id)
    while True:
        for video in page["videos"]:
            try:
                yield video["id"], get("/transcript", v=video["id"])["transcript"]
            except RuntimeError as err:
                if "PAYMENT_REQUIRED" in str(err):
                    raise
                print(f"skipping {video['id']}: {err}")
        if not page.get("has_more"):
            break
        page = get("/playlist", continuation=page["continuation_token"])
```

## JavaScript / TypeScript (Node 18+)

```ts
const BASE = "https://getyoutubetranscript.com/api/v1";

export async function getTranscript(video: string, language = "en") {
  const url = new URL(`${BASE}/transcript`);
  url.searchParams.set("v", video);
  url.searchParams.set("language", language);
  const res = await fetch(url, { headers: { Authorization: `Bearer ${process.env.YOUTUBE_TRANSCRIPT_API_KEY}` } });
  const body = await res.json();
  if (!body.success) throw new Error(`${body.code}: ${body.message}`);
  return body.data as { video_id: string; title: string; author_name: string; transcript: string; word_count: number };
}
```

## curl

```sh
curl -s "https://getyoutubetranscript.com/api/v1/transcript?v=dQw4w9WgXcQ" \
  -H "Authorization: Bearer $YOUTUBE_TRANSCRIPT_API_KEY"
```
