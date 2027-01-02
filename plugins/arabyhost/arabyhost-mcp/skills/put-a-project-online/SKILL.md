---
name: put-a-project-online
description: Take a finished project from a computer or a Git repository to a working website on shared or cPanel hosting, with its database, PHP version, scheduled tasks and HTTPS. Use when someone asks to deploy, publish, upload or host a site or app built with PHP, Laravel, WordPress, React, Vue, Astro, Next.js static export or plain HTML, including projects built with an AI coding tool. Uses the ArabyHost MCP server when it is connected.
---

# Put a project online

## 1. Know what you are deploying

Read the project before touching the server.

| Found in the project | It is | What goes on the server |
|---|---|---|
| Folders named `app`, `routes` and `storage`, and the Laravel framework among its dependencies | Laravel | The app outside the web folder, its `public` folder as the web root |
| A `wp-content` folder | WordPress | WordPress files and the database |
| JavaScript with a build step and no server | Static site (React, Vue, Astro, Vite) | The build output only: `dist`, `build` or `out` |
| JavaScript that starts its own server (Next.js, Express) | Node.js app | Needs a host with Node.js and a running process |
| Python with Django, Flask or FastAPI | Python app | Needs a host with Python and a running process |
| PHP files alone | Plain PHP | The files as they are |
| One HTML home page and its files | Static page | The files as they are |

Say so at once if the host cannot run it. Shared hosting usually serves PHP and static files. At ArabyHost, Node.js and Python run on the [AI plans](https://arabyhost.com/en/ai-hosting/), which include SSH.

## 2. Build it here, not there

- Run the build and the tests on the computer first. Do not upload the version control folder, the tests, the development packages or the settings file of the computer.
- Static sites under a folder such as `/app/` need that base path set before the build.
- For Laravel, send the production dependencies only, with the autoloader optimized.

## 3. Prepare the place

1. `list_sites`: choose the domain and its folder together with the person. A new address needs `create_subdomain` or `add_domain`.
2. Look at what is in the folder already. If a site lives there, stop and ask. Never write over it.
3. `create_database` when the project needs one. It can write the details straight into the site's own settings, so they never appear in the chat.
4. `set_php_version` and `set_php_settings` to what the project's documentation asks for.

## 4. Move the files

- From this computer: `write_file`, a folder at a time.
- From Git: `deploy_from_git` works only for a repository that is already connected to the hosting account and holds cPanel's deployment file, which says which files go where. A repository address alone is not enough. If it is not connected, ask the person to connect it in the panel first, or send the files with `write_file`.
- Do this after step 3, not before: the domain, its folder and the database must exist first. After a deployment, look in the folder with `list_files`. If it is empty, nothing was deployed.
- Upload a large project as one archive and unpack it there. Thousands of small files over FTP fail halfway.
- Laravel: point the domain at `public`. If the host only offers `public_html`, keep the app in a folder beside it and put the contents of `public` inside it, with the two paths in its first page corrected. The settings file must never be reachable from the web.

## 5. Finish the setup

- Production mode on, debug mode off, the site's real address, and a new application key.
- Run migrations once. Never drop tables in a database that has data.
- `add_cron_job` for a scheduler. Laravel needs its scheduler started once a minute.
- `check_ssl`, then `set_https_redirect` once the certificate is valid.

## 6. Prove it works

Open the home page and two inner pages with `check_site`, submit one form, and look at `read_error_log`. Try the settings file and the version control folder in the browser: both must be refused.

Then tell the person the address, what was created (database, cron line, subdomain), and what they must keep.
