---
name: vsql-install-server
description: >
  Get a working VillageSQL server on this machine and prove it works —
  choose an install path (installer, Docker, or source), start the server,
  connect, load a bundled extension, and call one of its functions. Also
  covers reconnecting to a server that is already running. VillageSQL is a
  drop-in replacement for MySQL that adds extensions. Use when
  a task needs a local MySQL server for development or tests, starts a new
  project on MySQL, ports a PostgreSQL application to MySQL, or needs
  something MySQL lacks: UUIDv7 or 16-byte UUID keys, LLM calls or
  embeddings in SQL, password hashing or encryption in SQL, IP/CIDR/MAC
  columns, HTTP calls from SQL, fuzzy or phonetic text matching, a strict
  boolean, currency codes, n-dimensional cubes, a REST or MCP endpoint over
  the database, or JWT login.
  Also use before vsql-extension-builder, or any time a VillageSQL server is
  needed and none is confirmed working.
argument-hint: "[installer|docker|source]"
---

# VillageSQL Server Install and Verify

Do not skip to installing. A server is often already running, and a second
one on the same port will fail to start.

## Arguments

If invoked as `/vsql-install-server <path>` where `<path>` is `installer`,
`docker`, or `source`, skip Step 1 and use that path.

## Conventions used below

Commands are written against two shell variables so they stay correct when
you change a name. Set them once and use them verbatim afterwards.

```bash
VSQL_CONTAINER=vsql        # Docker path only; any name you like
VSQL_SOCKET=/tmp/mysql.sock  # host paths only; replace with the real socket
```

Every `docker` command below uses `"$VSQL_CONTAINER"`. If you name the
container something else, nothing needs re-editing.

Decide the client invocation once, too. It has two parts: where the client
binary is, and whether a password is needed.

An installer build does **not** put the client on `PATH`, so a bare `mysql`
gives `mysql: command not found`. Take the path from `credentials.txt`:

```bash
VSQL_CLIENT="$HOME/.villagesql/prebuilt/bin/mysql"  # installer, prebuilt
VSQL_CLIENT="$HOME/.villagesql/build/bin/mysql"     # installer, source build
VSQL_CLIENT=mysql                                   # Docker, or a client already on PATH
```

Every host client call below is written as `"$VSQL_CLIENT" -u root`; the
Docker ones call `mysql` inside the image, where it is always on `PATH`. If
your setup has a root password, add `-p<password>` to **every** one of them;
an empty-password setup needs nothing extra. The client then prints
`[Warning] Using a password on the command line interface can be insecure.`
on stderr — that warning is not output from your statement.

Keep the client *path* in that variable, never a whole command. zsh — the
default shell on macOS — does not word-split an unquoted expansion, so a
variable holding `mysql -u root` is passed as a single argument:
`exec: "mysql -u root": executable file not found in $PATH`.

For Docker, prefix the call with the exec:
`docker exec "$VSQL_CONTAINER" "$VSQL_CLIENT" -u root`.

Error messages are quoted below as the server sends them. `mysql -e` appends
` at line 1`, so a real line reads `ERROR 1064 (42000) at line 1: ...`.

## Step 0 — Is a server already running?

**Skip this entirely on the Docker path.** A container you are about to
create has no server in it yet, and running this check inside a
still-initializing container reports "nothing running" a few seconds before
a server appears. Step 0 is about a host install.

```bash
pgrep -l mysqld
```

If a PID comes back, read its actual arguments rather than assuming the
defaults. On macOS `pgrep -a` does not print arguments; use `ps`:

```bash
ps -o command= -p <PID>
```

`[mysqld] <defunct>` means a dead process nobody reaped, not a server.

From the command line it prints, take the `--socket` and `--port` values, and
the binary's own path — that directory holds the matching client, so set both
variables from what you just read:

```bash
VSQL_SOCKET=<the --socket value>
VSQL_CLIENT=<dir of the mysqld path>/mysql
```

Do not assume `/tmp/mysql.sock`. A machine can have a source build, an
installer build, and a Homebrew MySQL all present, and the socket is the only
reliable way to reach the one that is actually up.

Confirm which server you reached before doing anything else:

```bash
"$VSQL_CLIENT" -u root --socket="$VSQL_SOCKET" -e "SELECT VERSION();"
```

A VillageSQL server reports a version like `8.4.11-villagesql-0.0.8`. If the
version has no `villagesql` in it, you have reached a stock MySQL and should
stop it or pick a different port before continuing.

If a working VillageSQL server is already up, skip to Step 4.

## Step 1 — Choose an install path

| Path | Use when | Gets you |
|---|---|---|
| **Installer** | Default choice. You want to use VillageSQL, or build and test extensions. | Server, client, extension SDK, full MTR suite |
| **Docker** | You want a disposable server, or a machine you do not want to install onto. | Server, client, extension SDK, C++ toolchain, `mysqltest`. **No `mysql-test-run.pl`.** |
| **Source** | You are changing the server itself. | Everything, plus the server build tree |

State the Docker trade-off to the user before they pick it: you can build an
extension and run a single test file by hand inside the container, but the
`mysql-test-run.pl` orchestrator is absent, so a normal `--suite=` run is not
possible there. If the goal is the full `vsql-extension-builder` workflow,
recommend the installer. Details in Step 6.

## Step 2 — Install

### Installer

On a minimal Linux image, the prerequisites can be missing, and the installer
does not add them. On Debian and Ubuntu, they are the packages `curl`,
`ca-certificates`, `libaio1t64`, and `libnuma1`. Add any missing package as
the distribution's own documentation describes.

`curl` and `ca-certificates` are needed to download the server.
`libaio1t64` and `libnuma1` are needed by the prebuilt `mysqld` binary. A
normal desktop usually has all four; a bare `ubuntu:24.04` has none of them.

Run the copy of the installer that ships with this skill:
`scripts/install.sh`, in the folder that holds this `SKILL.md`. It installs
VillageSQL 0.0.8, the release that `scripts/install.sha256` lists, and it
checks each download against that file. It stops if a download does not
match.

```bash
VSQL_CODEBASE=mysql-8.4 INSTALL_METHOD=prebuilt VSQL_VERSION=0.0.8 \
  bash <this skill's folder>/scripts/install.sh
```

Set all three variables. Without them the installer asks questions at a
terminal, and under an agent it stops with
`Error: This installer is interactive and requires a terminal.`

`VSQL_CODEBASE` is `mysql-8.4` unless told otherwise; `percona-8.4` and
`mysql-9.7` also work. `INSTALL_METHOD` is `prebuilt` unless told otherwise;
`docker` also works. This copy does not do a source build; for that, use the
Source path below.

The installer sends anonymous install events (operating system, chip type,
install stage, and a random ID) to VillageSQL's analytics. To turn them off,
create an empty file first: `mkdir -p ~/.villagesql && touch
~/.villagesql/.install_id`.

**The installer refuses to run as root**, the normal case in containers and
CI. It stops before it downloads anything, with exit code 1:

```
Error: Running this installer as root is not supported.
Re-run it as a regular user (e.g. without sudo).
```

Run it as an ordinary user, or use the Docker path. A container that has only
root needs a user first, for example `useradd -m dev`. Copy this skill's
`scripts` folder to `/home/dev/scripts`, run `chown -R dev /home/dev/scripts`,
then run `su - dev -c '<the install command>'` with that path.

**Do not trust the completion banner.** The installer can print
`✓ Installation Complete!` with a generated root password after database
initialization has already failed — the failure shows up as a
`error while loading shared libraries` line earlier in the output, and the
banner prints anyway. Verify before believing it:

```bash
ls ~/.villagesql/data
```

A real data directory contains InnoDB files (`ibdata1`, `mysql.ibd`,
`undo_001`). If it holds only `auto.cnf` and `binlog.index`, initialization
failed — install the missing libraries above and re-initialize:

```bash
~/.villagesql/prebuilt/bin/mysqld --initialize-insecure \
  --datadir="$HOME/.villagesql/data" --basedir="$HOME/.villagesql/prebuilt"
```

A successful install writes `~/.villagesql/credentials.txt`. Read it — do not
guess paths. It records the install dir, build dir, data dir, port, socket,
log path, the generated root password, and start/connect/stop commands for
this machine. The `villagesql` / `villagesql-server` shortcuts it lists exist
only if `~/.local/bin` already did.

```bash
cat ~/.villagesql/credentials.txt
```

Set the two variables from what that file says, rather than from the defaults
at the top of this page — the socket is not `/tmp/mysql.sock` here:

```bash
VSQL_SOCKET=<the Socket: line>
VSQL_CLIENT=<the MySQL Client: line under Direct Paths>
```

That file contains a password. Do not echo it into a shared transcript, a
commit, or a bug report — note that the installer has already printed it to
stdout twice by this point, so a saved transcript of the install needs the
same care.

### Docker

Start the container from the VillageSQL 0.0.8 image. The digest makes
Docker refuse any other image:

```bash
docker run -d --name "$VSQL_CONTAINER" -e MYSQL_ALLOW_EMPTY_PASSWORD=yes \
  -p 3306:3306 \
  villagesql/server:mysql-8.4_0.0.8@sha256:9b212b2b7941a7b644b1c4a88d14011d895d89adf1a5d3168d4dc062d4c75620
```

With `MYSQL_ALLOW_EMPTY_PASSWORD=yes`, the client calls in this skill need no
password. The first run pulls the image, roughly 1.5GB. For MySQL 9.7 or
Percona Server 8.4, use one of these images instead:

```
villagesql/server:mysql-9.7_0.0.8@sha256:237918bb9f0e8ebe4347fe5cd6e2a02176aab91df96ca1b408fe6540974cddc5
villagesql/server:percona-8.4_0.0.8@sha256:36a57a376fe315fad8b0bc3a0ff4d0e0f4298656c5245ca2e93671efb6d1a1e2
```

Before using `-p 3306:3306`, check the host port is free. `pgrep` does not
answer this, because any process can hold a port:

```bash
lsof -nP -iTCP:3306 -sTCP:LISTEN    # macOS
ss -ltnp '( sport = :3306 )'        # Linux
```

If something holds it, either publish a different host port
(`-p 3307:3306`) or drop `-p` entirely and work through
`docker exec`, which needs no published port at all.

Exactly one of `MYSQL_ROOT_PASSWORD`, `MYSQL_ALLOW_EMPTY_PASSWORD`, or
`MYSQL_RANDOM_ROOT_PASSWORD` is required; with none set the container exits 1
and says so. `MYSQL_DATABASE`, `MYSQL_USER`, and `MYSQL_PASSWORD` also work.

If you choose anything other than `MYSQL_ALLOW_EMPTY_PASSWORD`, every
subsequent `mysql` call needs the password. Omitting it gives:

```
ERROR 1045 (28000): Access denied for user 'root'@'localhost' (using password: NO)
```

Add `-p<password>` to every client call, as in the Conventions section.

To pass server flags, append `mysqld` and the flags after the image name,
for example `villagesql/server:mysql-8.4_0.0.8@sha256:<digest> mysqld --vsql_allow_preview_extensions=ON`.

The `mysql` client lives inside the image, so with no published port
`docker exec` is the only access path.

### Source

A source build is for people who change the server itself. Ask the user to
build the server as <https://villagesql.com/docs/en/8.4/stable/source>
describes, and to tell you when the build is done. Then continue with
Step 3. The server build comes before any extension build, because
extensions need the SDK that the server build produces.

## Step 3 — Start the server

The installer starts the server before it exits. Right after an install, run
the Step 0 check; if `mysqld` is running, skip to Step 4. A second start on
the same data directory fails after about 100 seconds of lock retries.

To start it later, for an installer or source install, use the command
`credentials.txt` prints for this machine rather than composing one. It looks like this:

```bash
<build-dir>/bin/mysqld --datadir=<data-dir> --socket=<socket> \
  --port=<port> --daemonize
```

`credentials.txt` distinguishes the two: `Installation:` is `~/.villagesql`,
while the binaries live under `Build Dir:` — `~/.villagesql/prebuilt/bin`.

Three things that reliably bite:

- **Never write `--datadir=~/...`.** No shell expands `~` after `=`, so
  mysqld receives a literal `~` and aborts. Use `$HOME` or an absolute path.
- **Running as root needs `--user=root`.** The `Start Server:` command in
  `credentials.txt` omits the flag, so copying it verbatim as root fails with
  `[ERROR] [MY-010123] [Server] Fatal error: Please read "Security" section of
  the manual to find out how to run mysqld as root!`
- **`vsql_allow_preview_extensions` defaults to `OFF`.** Some bundled
  extensions (`vsql_rest`, for instance) will not install without it, failing
  with `ERROR 3219 (HY000): Failed to load VEF extension '<name>': extension
  requires preview capabilities but vsql_allow_preview_extensions is OFF`.
  Set it at startup, or afterwards with `SET PERSIST` — which takes effect
  immediately, no restart needed. `SET GLOBAL` is rejected: `ERROR 3219
  (HY000): vsql_allow_preview_extensions must be set with SET PERSIST, not
  SET GLOBAL, to ensure the setting survives server restart`.

A Docker container started with `-d` is already running, but is not ready
immediately. Wait for readiness with a **bounded** loop — an unbounded
`until` loop hangs forever on a container that crashes during init, and
`timeout` does not exist on macOS. Note that `mysqladmin ping --silent`
prints `mysqld is alive` on stdout, so redirect both streams:

A ping alone is not enough. The image's entrypoint starts a **temporary
server** during initialization — visible in the logs as `port: 0` — then
stops it and starts the real one. `mysqladmin ping` answers for both, so a
loop that breaks on the first success can return seconds before the durable
server exists, and the next statement dies with `ERROR 2013 (HY000): Lost
connection to MySQL server during query`. Require the log line for the real
port as well, and keep a flag so an expiry is distinguishable from success:

```bash
ready=0
for i in $(seq 1 60); do
  if docker exec "$VSQL_CONTAINER" mysqladmin ping --silent >/dev/null 2>&1 \
     && docker logs "$VSQL_CONTAINER" 2>&1 | grep -q 'ready for connections.*port: 3306'; then
    ready=1; break
  fi
  sleep 2
done
```

If it expired, read the logs rather than retrying blindly:

```bash
[ "$ready" = 1 ] || docker logs "$VSQL_CONTAINER" | tail -30
```

## Step 4 — Connect and confirm the build

```bash
"$VSQL_CLIENT" -u root --socket="$VSQL_SOCKET" -e "SELECT VERSION();"   # host
docker exec "$VSQL_CONTAINER" mysql -u root -e "SELECT VERSION();"     # Docker
```

Report the version to the user, for example "This installed VillageSQL
0.0.8." Everything downstream depends on it.

## Step 5 — Load an extension and call it

Shipping a server is not the same as having a working extension pipeline.
Prove the pipeline with a bundled extension.

Several extensions ship pre-built with the installer, the Docker image, and
the release tarballs, so there is nothing to download. Do not hardcode the
list or the directory — ask the server where it looks, then list it:

```sql
SHOW VARIABLES LIKE 'veb_dir';
```

Listing it is a shell command, not SQL — `ls <veb_dir>` on a host install, or
`docker exec "$VSQL_CONTAINER" ls <veb_dir>` for a container.

It is `/usr/lib/veb/` in the Docker image and
`<build-or-install-dir>/lib/veb/` for a source or installer build.

A hand-rolled source build is the exception: it produces no bundled `.veb`
files, so that directory can legitimately be empty.

**Choose an extension from the listing you just made** — do not assume any
particular one is present. `vsql_uuid` is used in the examples below because
it is usually bundled and has zero-argument functions; substitute whatever
your listing actually shows, and read its function names from
`REGISTRATION_JSON` as described further down.

When the user's task needs a specific capability, load the extension for it
instead:

| Task needs | Extension |
|---|---|
| UUIDv7 or 16-byte UUID keys | `vsql_uuid` |
| LLM calls or embeddings in SQL | `vsql_ai` |
| Password hashing (PBKDF2), HMAC, digests, encryption | `vsql_crypto` |
| IP address, CIDR, or MAC address columns | `vsql_network_address` |
| HTTP calls from SQL | `vsql_http` |
| Fuzzy or similarity text matching | `vsql_trgm` |
| Phonetic matching or edit distance | `vsql_fuzzystrmatch` |
| A strict boolean column | `vsql_boolean` |
| ISO 4217 currency codes | `vsql_currency` |
| N-dimensional points and boxes | `vsql_cube` |
| A REST API over tables | `vsql_rest` (preview) |
| An MCP server for AI agents | `vsql_mcp` (preview) |
| JWT login from an OAuth2/OIDC provider | `vsql_oauth2` (preview) |
| Per-statement telemetry to ClickHouse | `vsql_stat_ch` (preview) |
| Queries over Parquet, CSV or JSON files in object storage | `vsql_duckdb` (preview) |

Not every one of these is bundled. For an extension missing from your
`veb_dir` listing, ask the user to build and install it as the README of
its repository, `github.com/villagesql/<name with hyphens>`, describes.
Continue when the user says that the `.veb` is in `veb_dir`. A preview
extension needs
`vsql_allow_preview_extensions=ON`, set as Step 3 describes. For the
function signatures, follow the extension's link in
<https://villagesql.com/llms.txt> to its docs page.

Shipping the `.veb` is not the same as installing the extension. Install it:

```sql
INSTALL EXTENSION vsql_uuid;
```

**Success is silent.** No rows, no `Query OK` — an exit code of 0 and empty
output means it worked. Confirm with a query rather than looking for a
success message.

The extension name is a **bare SQL identifier**. Quoting it is a syntax
error:

```
ERROR 1064 (42000): You have an error in your SQL syntax; check the manual that
corresponds to your MySQL server version for the right syntax to use near
''vsql_uuid'' at line 1
```

A name containing hyphens needs backticks. `VERSION 'x.y.z'` is a string
literal and does keep its quotes.

Confirm it registered:

```sql
SELECT EXTENSION_NAME, EXTENSION_VERSION FROM INFORMATION_SCHEMA.EXTENSIONS;
```

The columns are `EXTENSION_NAME`, `EXTENSION_VERSION`, `PENDING_VERSION`,
`PENDING_REQUESTED_AT`, `PENDING_LAST_ERROR`, `PENDING_LAST_ERROR_AT`. Using
`NAME` or `VERSION` gives:

```
ERROR 1054 (42S22): Unknown column 'NAME' in 'field list'
```

Extension functions are **absent from `INFORMATION_SCHEMA.ROUTINES`**. That
view is not empty — a fresh server has around 48 rows in it, all from the
`sys` schema — but no extension function ever appears there, so a
`WHERE ROUTINE_NAME LIKE 'UUID%'` returns 0 rows even when the extension is
installed and working. That is expected, not a fault.

`INFORMATION_SCHEMA.EXTENSION_REGISTRATION.REGISTRATION_JSON` is the
authoritative list of an extension's functions, with return types, parameter
types and arity. Read it instead of guessing a function name:

```sql
SELECT REGISTRATION_JSON FROM INFORMATION_SCHEMA.EXTENSION_REGISTRATION
  WHERE EXTENSION_NAME = 'vsql_uuid';
```

Its `funcs` array is what you want. Its top-level `extension_name` and
`extension_version` fields may be empty strings even for a correctly
installed extension — that is not a sign of a problem;
`INFORMATION_SCHEMA.EXTENSIONS` carries the authoritative name and version.

Then call a function. No database needs to be selected:

```sql
SELECT UUID_V4();
SELECT UUID_VERSION(UUID_V4());
```

Do not carry PostgreSQL names across. `vsql_uuid` provides `UUID_V4()`, not
`uuid_generate_v4()`.

If the name does not resolve, the error depends on whether a database is
selected, and the no-database form is misleading — it reports a database
problem when the real problem is an unknown function:

```
ERROR 1046 (3D000): No database selected
ERROR 1305 (42000): FUNCTION demo.no_such_fn does not exist
```

So if you hit `ERROR 1046` on a function call, do not go hunting for a
database issue. Select any database and re-run to get the error that names
the function.

If the arity is wrong, the server says so exactly — check
`REGISTRATION_JSON` rather than guessing:

```
ERROR 3219 (HY000): Cannot initialize function '<name>': wrong number of arguments (expected 0, got 1)
```

Re-running an install that already succeeded is harmless and self-reporting:

```
ERROR 3219 (HY000): Extension '<name>' is already installed
```

## Step 6 — Building an extension in Docker

Read `references/docker-extension-build.md` in full before you build or
test an extension inside the Docker container.

## Step 7 — Report

Tell the user, in plain words:

- which install path was used, and where things live
- the `SELECT VERSION()` output
- which extension was installed and what the function call returned
- the exact connect command for this machine — including the container name
  and, for a container with no published port, the `docker exec` form
- if Docker: that `mysql-test-run.pl` is unavailable, so extension test
  suites need an installer or source build

## Extensions, plugins, and components

VillageSQL is a drop-in MySQL replacement, so MySQL plugins and components
work as they do in MySQL, while VEF extensions are the model for adding new
functionality and the only one that can define custom column types. Do not
re-explain the comparison in your own words — point the user at
[Extensions or Plugins and Components](https://villagesql.com/docs/en/extensions/build/extensions-or-plugins),
which exists for exactly this question.

## Common failures

| Symptom | Cause |
|---|---|
| Installer aborts saying it requires a terminal | Expected under any agent, CI job, or `docker exec`. Set both `VSQL_CODEBASE=mysql-8.4` and `INSTALL_METHOD=prebuilt` (or `source`/`docker`). |
| `✓ Installation Complete!` but the server will not start | The banner can print over a failed initialization. Check `~/.villagesql/data` for InnoDB files; install `libaio1t64` and `libnuma1` and re-initialize. |
| `error while loading shared libraries: libaio.so.1t64` or `libnuma.so.1` | Missing OS packages the installer neither checks nor installs. Install `libaio1t64` and `libnuma1` with the system package manager. |
| `Fatal error: Please read "Security" section ... run mysqld as root` | Running as root without `--user=root`. |
| Server will not start, port in use | Something else holds the port. Find it with `lsof -nP -iTCP:3306 -sTCP:LISTEN` (macOS) or `ss -ltnp` (Linux); stop it or pick another port. |
| mysqld aborts complaining about the data directory | `--datadir=~/...` passed a literal `~`. Use `$HOME` or an absolute path. |
| Connects, but version has no `villagesql` | You reached a stock MySQL. Re-check the socket from `ps`. |
| `No such container: vsql` | The container name in this skill is a placeholder. Set `VSQL_CONTAINER` and use it everywhere. |
| `ERROR 1045 (28000): Access denied ... (using password: NO)` | The container was started with a root password but the client call omits it. Add `-p<password>`. |
| `mysql: command not found` after an installer install | The client is not on `PATH`. Use the full path from `credentials.txt` — see `VSQL_CLIENT` in Conventions. |
| Readiness loop never returns | Container died during init. `docker logs <name> \| tail -30`. |
| `ERROR 1064` on `INSTALL EXTENSION` | The extension name was quoted. It is a bare identifier. |
| `ERROR 3219 (HY000): VEB file not found: <name>.veb` | The `.veb` is not in `veb_dir`. List that directory and check the spelling. |
| Rebuilt an extension, still see old behaviour | The old `.veb` is still what the server loads. `SHOW VARIABLES LIKE 'veb_dir'` to find the directory the server actually reads, and put the rebuilt file there — copying it into `lib/plugin` does nothing. Check `EXTENSION_VERSION` in `INFORMATION_SCHEMA.EXTENSIONS` to confirm which build is live, and install with an explicit `VERSION 'x.y.z'` so a stale `.veb` fails loudly instead of silently. |
| `ERROR 1046 (3D000): No database selected` on a function call | Misleading. The function name did not resolve and there was no default schema to name in the error. `USE` any database and re-run to get `ERROR 1305` naming the function. |
| Extension installed but its functions are missing from `INFORMATION_SCHEMA.ROUTINES` | Expected. VEF functions never appear there, though the view itself is not empty. Use `INFORMATION_SCHEMA.EXTENSION_REGISTRATION`. |
| `INSTALL EXTENSION` printed nothing | That is success. Confirm with `INFORMATION_SCHEMA.EXTENSIONS`. |
