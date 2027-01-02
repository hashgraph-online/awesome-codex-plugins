# Share a file from the terminal with a private link

> Serve one local file on 127.0.0.1, publish it with qURL, and send the link that fits: reusable until a set time, or one opening. No account, no upload.

Source: https://layerv.ai/guides/share-a-file-from-the-terminal/

This procedure is bundled with the qURL plugin. Read SKILL.md and its private
policy reference first. Their access, approval, installation and cleanup rules
apply to every command here. Use a reusable link only when the user requested
it. Never change an existing access policy or publish a replacement to work
around an error without the user's approval. The Python download below is an
executable file server, not an instruction update; read its complete source
before running it and use the tool's approval rules. Stop if it serves more
than the selected file or binds beyond 127.0.0.1.

---

[← All guides](https://layerv.ai/guides/) 

# Share a file from the terminal, with the link you meant to send

## Why qURL here

The file is never uploaded or stored anywhere else: each download streams from your computer through qURL™, under the link you chose, and every other path stays unreachable. There is no account, API key or storage bucket to set up.

[See how qURL compares to S3 presigned URLs →](https://layerv.ai/compare/qurl-vs-s3-presigned-urls/)

Copies a prompt for any agent that runs commands. 

## What you need

- The qURL CLI 4.3.0 or later
- A bash or zsh shell on macOS or Linux
- Python 3, for the one-file server
- The file, on the machine where you run qurl

Content updated November 23, 2026.

## Two people, ten minutes, no approval

1. ### Serve the file  
In its own terminal; leave it running.  
```  
curl -fsSLO https://layerv.ai/tools/serve-one-file.py &&
python3 serve-one-file.py 'report.pdf' 8808
```  
[Read serve-one-file.py →](https://layerv.ai/tools/serve-one-file.py)
2. ### Publish it  
In a second terminal. It prints the CRID.  
```  
qurl publish http://127.0.0.1:8808 --name "report.pdf"
```
3. ### Make one reusable ten-minute link  
Send both people the "qurl" value after the start has passed.  
```  
read START END < <(python3 -c 'import datetime as d; s=d.datetime.now(d.timezone.utc).replace(microsecond=0)+d.timedelta(seconds=30); print(s.strftime("%Y-%m-%dT%H:%M:%SZ"), (s+d.timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:%SZ"))')
qurl share <CRID> --not-before "$START" --expires-at "$END" --one-time-use=false -o json
```

## Choose the link before you publish

__Choose the link before you publish__
| Who should get it                                         | Make                                                                                                                                                                   | A forwarded copy                                                    | Opened a second time                                             |
| --------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------- | ---------------------------------------------------------------- |
| Anyone you send it to, until a set time, with no approval | A scheduled link with --one-time-use=false                                                                                                                             | Works for whoever receives it, until the link ends                  | Works, until the link ends                                       |
| Whoever opens it first, once                              | qurl share with --ttl                                                                                                                                                  | Works only if nobody opened the link before                         | “Access link invalid”                                            |
| Named people, checked by email, with no approval from you | An invitation: qurl publish <app> --name "File download" --access invite\_only, then qurl access invite <CRID> --email <address>. qurl share makes no links for a resource published this way | Lets nobody else in: the invited mailbox and passkey are the way in | The invited person gets in again until you revoke the invitation |
| People who ask, after you approve each one                | Access requests: qurl publish <app> --name "File download" --access review, then qurl access approve for each request. qurl share makes no links for a resource published this way            | The address lets anyone ask; nobody gets in until you approve them  | An approved person gets in again until you revoke them           |

## Steps

Serve just that file on 127.0.0.1 with the short Python server below, publish it with `qurl publish`, then make the link that matches who should get it: a reusable link for a set time, or one that opens once. Recipients need only a browser, and nothing is uploaded. Keep your computer awake and the server running until the link expires.

1. ### Install the qURL CLI  
On macOS, install it with Homebrew. On Linux and Windows, download the package for your platform from the latest release; the CLI page lists each one. For commands with --name, qurl --version must print 4.0.0 or later. Update an older CLI before copying those commands. Nothing asks you to sign up.  
```  
brew install layervai/tap/qurl
brew upgrade qurl
qurl --version
```
2. ### Check which qurl your shell runs  
This recipe needs qurl 4.3.0 or later: earlier releases cannot make a link that more than one person can open, and releases before 4.0.0 have no --name flag, which the service now requires. If the version is older, update it and run the three lines again.  
```  
command -v qurl
qurl --version
qurl share --help | grep -e --one-time-use
```

**Check:** qurl --version prints 4.3.0 or later, and the last command prints the --one-time-use line of the help. If command -v prints a path you did not just install, an older qurl comes first on your PATH.
3. ### Serve only that file, in its own terminal  
qurl shares an HTTP address, not a path on disk, so the file needs a server. Run these in the folder that holds the file; the first line downloads a short Python script, which you can read before you start it. It listens on 127.0.0.1 only, so nothing on your network can reach it, and answers with the file at / and /report.pdf, under its own name. Every other path is a 404, including the files beside it and dotfiles. It reads the file on every request: to send a fixed version of a file you are still editing, copy it and serve the copy. Leave it running until you stop sharing; Ctrl+C stops it.  
[Read serve-one-file.py →](https://layerv.ai/tools/serve-one-file.py)  
```  
curl -fsSLO https://layerv.ai/tools/serve-one-file.py &&
python3 serve-one-file.py 'report.pdf' 8808
```  
Serving only report.pdf at http://127.0.0.1:8808/ (Ctrl+C stops it)
4. ### Check that it serves the file and nothing beside it  
In a second terminal. The first line shows the name the download is saved under; any other path should answer 404.  
```  
curl -sI http://127.0.0.1:8808/ | grep -i content-disposition
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8808/some-other-file   # 404
```  
Content-Disposition: attachment; filename="report.pdf"; filename*=UTF-8''report.pdf  
404
5. ### Publish it  
The first publish creates this device’s identity, with no account or API key, and starts a background service that keeps serving after you close the terminal while you stay logged in. Recipients see the name on the Airlock, the page they see before they connect. The resource is private: its CRID opens nothing for anyone else, and you decide who gets in with the link you make next.  
```  
qurl publish http://127.0.0.1:8808 --name "report.pdf"
```  
Published  
  Target:  http://127.0.0.1:8808  
  Access:  private — only you and the people you allow can open it  
  Status:  serving  
CRID: aeysk74bipiuilmp7uyx6yfqdb4jetztapweiufw4flzjx3uoewuhozy7jfa

**Check:** Access says private and Status says serving.
6. ### Download it yourself, without using a recipient’s link  
`qurl get` works on the device that published, and fetches through qURL the bytes a recipient will get. It makes a link of its own and uses that, so no link you send is used up. On Linux, use sha256sum in place of shasum -a 256.  
```  
qurl get <CRID> --file check-report.pdf
shasum -a 256 report.pdf check-report.pdf
```  
Warning: UNVERIFIED publisher, no name provided (not confirmed by LayerV). Created 2026-11-23.  
Saved to check-report.pdf (590 bytes).  
20467a8471d0ae3736bb1a33c3b30e89b24edc84307950006dff707e1843fb8b  report.pdf  
20467a8471d0ae3736bb1a33c3b30e89b24edc84307950006dff707e1843fb8b  check-report.pdf

**Check:** The two hashes match.
7. ### Make the link that matches who should get the file  
Pick one from the table above before you run anything. Both commands print JSON; send only the value of "qurl". It is a secret: whoever holds it can use it as the table says.

**Several people, for a set time, with no approval:** A scheduled link that anyone holding it can open until it ends. qurl needs the start in the future, so the first line starts it 30 seconds from now and ends it ten minutes later; change minutes=10 for another window. Send the link once the start has passed: a browser that opens it earlier sees “Access starts later”.  
```  
read START END < <(python3 -c 'import datetime as d; s=d.datetime.now(d.timezone.utc).replace(microsecond=0)+d.timedelta(seconds=30); print(s.strftime("%Y-%m-%dT%H:%M:%SZ"), (s+d.timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:%SZ"))')
qurl share <CRID> --not-before "$START" --expires-at "$END" --one-time-use=false -o json
```  
{  
  "qurl": "https://qurl.link/#qv2t1.3.1.1.eyJ2IjoyLCJpc3MiOiJxdXJsLXNlc…",  
  "crid": "aeysk74bipiuilmp7uyx6yfqdb4jetztapweiufw4flzjx3uoewuhozy7jfa",  
  "expires_at": "2026-11-23T21:28:04Z",  
  "expires_in_seconds": 619,  
  "resource_created_at": "2026-11-23T21:17:22.591198466Z",  
  "publisher": {  
    "verified": false  
  }  
}  
There is no "single\_use" field: the link is reusable. expires\_at is the end of the window, and it also ends sessions the link opened.

**One person, whoever opens it first:** \--ttl is how long the link waits to be opened. The first opening uses it up and starts one session for that browser.  
```  
qurl share <CRID> --ttl 10m -o json
```  
{  
  "qurl": "https://qurl.link/#qv2t1.3.1.1.eyJ2IjoyLCJpc3MiOiJxdXJsLXNlc…",  
  "crid": "aeysk74bipiuilmp7uyx6yfqdb4jetztapweiufw4flzjx3uoewuhozy7jfa",  
  "type": "tunnel",  
  "expires_at": "2026-11-23T21:27:34.09464852Z",  
  "expires_in_seconds": 600,  
  "single_use": true,  
  "resource_created_at": "2026-11-23T21:17:22.591198466Z",  
  "publisher": {  
    "verified": false  
  }  
}  
"single\_use": true. Send it in a direct message, and don’t open it yourself to check it: that would use it. For a second person, run the command again; each link is separate.
8. ### Send the link  
Send the "qurl" value, and nothing else from the output. The CRID is not a way in for anyone but you. Keep the computer awake and the file server running until the link expires.
9. ### Stop sharing  
Ctrl+C in the server’s terminal makes the file unreachable at once, even through a link that has not expired. `qurl stop` stops qURL serving it until `qurl start`; `qurl delete` retires the resource and every link to it, and frees one of your shares. Without an account you can keep up to 3 active resources, with links that last up to 24 hours.  
```  
qurl stop <CRID>          # pause; qurl start <CRID> resumes
qurl delete <CRID> --yes  # permanent
```

## What the recipient sees

The recipient opens the link in any browser.

qurl.link checks it, the browser moves to a ….qurl.site address, and report.pdf downloads under that name, with no account and no install. In Chrome the download starts on its own; some browsers, such as Safari on iPhone, ask before saving it. Opened before a scheduled start, the page says “Access starts later” with the time. Opened after the link ends, or a second time for a one-time link, it says “Access link invalid” with failure code QURL-EXPIRED. If your computer is asleep or the server is stopped, the download fails.

## Link expiry and session length are different

A link decides who can start a session and until when. The session is what the browser uses to download.

__Link expiry and session length are different__
| Setting                                 | What it limits                                   | When it ends                                                               |
| --------------------------------------- | ------------------------------------------------ | -------------------------------------------------------------------------- |
| \--expires-at, on a scheduled link      | When anyone holding the link can start a session | At that time, which also ends sessions the link opened                     |
| \--ttl, on a one-time link              | How long the link waits to be opened             | At the first opening or at --ttl, whichever comes first                    |
| \--session-duration, on a one-time link | How long the opened session lasts                | 1 hour by default, 24 hours at most; an expired link does not end it early |

## Troubleshooting

__Troubleshooting__
| If you see                                                                           | Do this                                                                                                                                                                                                                                                           |
| ------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| publish fails with “Name Required (HTTP 400)”, and qurl publish --help has no --name | The qurl your shell runs is older than 4.0.0\. On macOS run brew update, then brew upgrade qurl; elsewhere install the latest release. Then run command -v qurl and qurl --version again: an older copy earlier on your PATH keeps answering until you remove it. |
| share says “--one-time-use requires --not-before and --expires-at”                   | A reusable link has to be a scheduled one. Use the two-line command that sets START and END.                                                                                                                                                                      |

__More troubleshooting__
| If you see                                                                                       | Do this                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| ------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| share says the times need “whole-second RFC 3339 timestamps with a future start and a later end” | The start had already passed when qurl checked it. Run both lines again together; the first one computes a fresh start.                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| share answers “Resource Not Found (HTTP 404)” right after publish worked                         | Two causes. If the resource was published with --access (invite\_only, review or another policy), qurl share makes no links for it, even for you: use invitations or approvals, do not republish without --access unless the user approves that access change. Otherwise qurl share ran as another identity than qurl publish: another user, another HOME, or another state folder (XDG\_STATE\_HOME, QURL\_CONNECTOR\_STATE\_DIR). Run qurl whoami in both places and compare the Owner line, and run share where you published. If neither applies, email support@layerv.ai with the CRID, the UTC time and qurl --version. |
| share says “This qURL Connector is stopped”                                                      | qURL is not serving the resource. Start the file server, run qurl start <CRID>, and check that qurl status <CRID> says serving. A scheduled link can still be made while the resource is stopped, so check the status before you send one.                                                                                                                                                                                                                                                                                                                                                            |
| publish says “a native share daemon is running at another or not-yet-ready socket”               | Each user has one qurl background service, and this usually means another qurl install or state folder started it. Run qurl from the same install and environment as that service. On macOS, launchctl print gui/$(id -u)/ai.layerv.qurl.share-daemon shows which program runs it. In a test environment, publish with --foreground instead: the share then lasts as long as that process runs.                                                                                                                                                                                                       |
| share fails with “Creation Failed (HTTP 500)”                                                    | A scheduled link for a resource published with --access (invite\_only, review or another policy) fails this way: qurl share makes no links for such a resource. Use invitations or approvals. Do not republish without --access unless the user approves that access change. Otherwise, note the UTC time, since this error prints no request ID, and retry once; if it persists, email support@layerv.ai with the CRID, that time, qurl --version and the command you ran, never a link. A healthy connector shows only that qURL can reach the file server: the handoff is done when a recipient downloads the file.                   |
| The recipient sees “Access starts later”                                                         | They opened a scheduled link before its start. Opening it again after the time on the page works; the early visit used nothing up.                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| The recipient sees “Access link invalid”, failure code QURL-EXPIRED                              | The link has ended, or a one-time link was already used. Make a new link; you do not need to publish again. [Fix a one-time link that was already used →](https://layerv.ai/guides/one-time-link-already-used/)                                                                                                                                                                                                                                                                                                                                                                                       |
| The server stops with “Address already in use”                                                   | Something else listens on port 8808\. Pass another port after the file name, for example python3 serve-one-file.py report.pdf 8809, and publish http://127.0.0.1:8809.                                                                                                                                                                                                                                                                                                                                                                                                                                |
| publish says this Linux session “can’t reach a systemd user manager”                             | You are in a container or sandbox without a user service manager. Run qurl publish with --foreground; sharing lasts as long as that process runs. [Container and CI setup →](https://layerv.ai/guides/share-from-a-container-or-ci/)                                                                                                                                                                                                                                                                                                                                                                  |

## Frequently Asked Questions

Who else can get the file while it’s shared? 

Whoever holds a link, as the table above says: a reusable link works for anyone it reaches until it ends, a one-time link for the first opener only. The session a link starts belongs to the browser that opened it: another browser, even on the same public IP, cannot use that session and must open the link itself, which works only if the link still allows it. Nobody reaches the files beside it: the server answers 404 for every other path.

What has to stay running, and what if my laptop sleeps? 

The computer, the file server and qurl’s background service. The service reconnects after sleep, but nobody can download while the computer sleeps, and the link’s time keeps running. Closing the terminal that ran qurl publish is fine; closing the server’s terminal stops the file.

Do later downloads get the file as it was, or as it is now? 

As it is now: the server reads the file on every request. Do not edit the served file during a download; that can interrupt or corrupt the copy. To send a fixed version of a file you are still editing, copy it, for example cp report.pdf report-v1.pdf, and serve the copy.

Can I share a dotfile, such as .env.example? 

Yes: pass its path to the server, which keeps the name, and the files beside it, .env included, stay at 404\. Anyone holding the link can read the file, so never share a real secrets file this way.

Can a CI job or script fetch the file without a browser? 

Yes, with its own qurl. On that machine, qurl whoami -o json prints device\_public\_key\_b64; on yours, qurl grants <CRID> --add with that key. The other machine then runs qurl get <CRID> --file report.pdf and compares the SHA-256\. A link from qurl share opens only in a browser. The publishing machine must keep serving until the fetch finishes: with --foreground, the share ends when that process exits.

Can I give three reviewers separate links and take one back? 

Run qurl share once per reviewer: each link is separate, and a one-time link works for one opening. Taking back one link before it ends needs an account and the API. To revoke one person from the CLI, invite each reviewer by email instead and revoke that invitation; the other two keep theirs.

Only a named client should get it, and I’ll be offline. Does that work? 

Yes, with an invitation: A named recipient. Only the invited address can get in: the person verifies their mailbox. They can continue with email or save a passkey for next time, unless the publisher requires a passkey. Strangers cannot ask for access. A verified mailbox is not proof of legal identity. You approve nothing, so you can be away, but your computer and the file server must stay on.

## Related Resources

[Guide: One-time download links, and why expiry is not enough →](https://layerv.ai/guides/one-time-download-links/) [Guide: Give a contractor temporary access →](https://layerv.ai/guides/give-a-contractor-temporary-access/) [Guide: Revoke access to a shared app →](https://layerv.ai/guides/revoke-access-to-a-shared-app/) [Guide: Share from a container or CI →](https://layerv.ai/guides/share-from-a-container-or-ci/) [qurl CLI reference →](https://layerv.ai/cli/) [Find a qURL Desktop download to share files without a terminal →](https://layerv.ai/desktop/#get-desktop)

## Share a file with one person now

Serve the file on 127.0.0.1, publish it, and make a link that opens once. Use the scheduled-link option above when several people need access. No account, no upload.

[Or use the CLI →](https://layerv.ai/cli/)



---

*This markdown version is auto-generated from [https://layerv.ai/guides/share-a-file-from-the-terminal/](https://layerv.ai/guides/share-a-file-from-the-terminal/) for AI agents. Curated agent resources: [llms.txt](https://layerv.ai/llms.txt). For the full interactive experience, visit the HTML version.*
