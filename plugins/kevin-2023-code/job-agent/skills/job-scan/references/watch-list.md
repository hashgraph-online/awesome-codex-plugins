# The watch list

The companies whose jobs they want to see as they go up.<!--local--> In a local workspace it is `portals.yml`: `companies` (name, system, board name) and `filters` (titles, places, age), read by `job-agent scan`.<!--/local--> On TrueInterview it is what they told you, kept as a note (`list_context_notes`, topic `target_companies`), and `search_jobs` with `company` reads their open roles.

The list decides who gets looked at, so a stale one narrows the search without anyone noticing. Whenever a company comes up that they like (they name it, paste a job from it, or you just evaluated one), check whether it is on the list under any spelling, and offer to add it. A one-off stays off. A company on their do-not-apply list is never added: to watch it, they take it off that list first.

## Adding companies

1. **Collect the names**, one or many. Good sources beyond what they name: employers that keep turning up in web searches and saved roles but aren't on the list. Leave out the ones already there and the do-not-apply list, count a company once however it is spelled, and let the candidate choose.
2. **Find each board.** `search_jobs` with `company` shows whether TrueInterview already covers it.<!--local--> For the local scan, `job-agent discover "<Company>"` tries its likely board names and only shows what it finds.<!--/local--> Finding a board takes no research and no helper agents.
3. **Show the result before anything is written**: a table of the boards found (company, system, open roles, example titles, link) and the companies not found, with the reason. A board counts as found when it exists and lists at least one job.
4. **Add what they agree to**: a `target_companies` note<!--local-->, and in the workspace `job-agent discover "<Company>" --write`, which adds one line to `portals.yml` and leaves the rest alone. A company already on it isn't added twice<!--/local-->.
5. **Read them once now**: offer to look for matching roles at the new companies straight away.

## What the result may need

| Finding | What it means | Do |
| --- | --- | --- |
| **Five open roles or fewer** | Found, but it may be another company with the same name, a subsidiary, or a side board | Compare the titles and places with the company's own site before relying on it |
| **Many roles, wrong ones** | A parent company, a regional branch or a namesake. No check catches this by itself | Show two or three titles and ask "is this them?" |
| **The board exists, no open roles** | Not hiring today | Not added by default: offer to look again later, or add it now if they want it watched anyway |
| **Not found, and you know the system** | The board name differs from the company name. Ashby names keep their capitals ("DeepL", "AlephAlpha") | Follow a job link on the careers page: the board name is in it<!--local-->. Try it with `job-agent discover "<Company>" --slug <board>`<!--/local--> |
| **A board name with a dot** | Systems that put the name in the web address (`<name>.recruitee.com`, `<name>.bamboohr.com`, `<name>.breezy.hr`) take one word there, so a name like `foo.bar` can't be theirs | Correct the name; trying it again changes nothing |
| **Workday** | Its address has a site name nobody can work out from the company name (`NVIDIAExternalCareerSite`, `External_Career_Site`) | Take it from a job link: `https://<company>.<instance>.myworkdayjobs.com/<site>`. Never guess the site. With the company and site known and only the instance missing (`wd1`, `wd5`, `wd12`), trying the few common ones is fine. Then read it through its feed (`references/sources.md`) |
| **No feed at all** | The company's own page, or a system without one | Keep the careers link and read the page in the browser at each scan |

A company that is read by hand needs its careers link kept, so nobody searches for it again: in the `target_companies` note<!--local-->, or in `portals.yml` as a comment line under `companies`, since the scan reports an entry on a system it doesn't know as an error (`# by hand: Nvidia, https://…, Workday`)<!--/local-->.

## Keeping it true

- **A saved link that fails or moves**: name it in the scan summary, find the new page (`references/sources.md`), and change it on their word. Companies change systems: a board that suddenly lists nothing, or has lost half its jobs or more, has probably moved.
- **Zero jobs isn't broken**, and a company nobody reads isn't empty. Say which: "nothing open", "couldn't read", or "not covered".
- **They found a job the scan never showed**: work out why (a title word, a place, its age, the company not on the list, a board that can't be read), and propose the one change that would have caught it.
- **Title words**: once a month, or after their targets change, look at what each word brought in. One that brings nothing, or only what another word brings too, can go. One that brought five or more roles that nearly all scored D or F is noise: propose a word to exclude, or a longer phrase. Judge a word by what only it finds.
- **Never change the filters or the list without their yes**: show the exact lines first.
- A target role that changed changes the title words and the saved searches as well: go through them together.
