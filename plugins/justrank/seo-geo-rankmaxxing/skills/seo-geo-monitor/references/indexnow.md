# IndexNow

Free, no account. One request tells Bing and the other participating engines that addresses were
added, changed or removed. Google does not take part.

1. Make a key: `python3 -c "import secrets; print(secrets.token_hex(16))"`
2. Put a text file `<key>.txt` containing only the key in the root of the site (in code: the public
   directory), and deploy.
3. Check: `curl -s https://example.com/<key>.txt` prints the key.
4. Send:

```bash
python3 <skill>/scripts/indexnow.py --key <key> --host example.com \
  https://example.com/new-page https://example.com/changed-page
```

The key is public by design (anyone can read the file), it only proves that you control the host.
Cannot place a file in the root: put it elsewhere on the host and pass `--key-location`; it then
covers only addresses under that directory.

| Status | Meaning |
|---|---|
| 200, 202 | accepted (202: the key file is still being checked) |
| 403 | key file missing or with other content |
| 422 | addresses from another host, or wrong key format |
| 429 | too many requests, wait |

Some platforms send IndexNow themselves (several SEO plugins and CDNs have a switch for it): check
before adding a second sender.
