# Security Policy

## Reporting a vulnerability

Please report privately with GitHub's **Report a vulnerability** button (the repository's
**Security** tab, then **Advisories**). Do not open a public issue for a security problem.

A skill is instructions an agent follows on your computer, sometimes with scripts it runs, so
reports are welcome: a skill that could be made to run a command it should not, send data
somewhere, or weaken a safety setting of the agent. Include the skill, the agent and its version,
and the steps.

## What a skill may do

- **Nothing runs on install.** Installing copies text files; a skill acts only when your agent
  reads it for a task, with your agent's usual permissions and prompts.
- **No network access unless the skill says so.** A skill that needs the network names it in its
  `description` and `compatibility` fields. No skill sends your code, prompts or files anywhere.
- **No secrets.** No skill asks for, stores or prints a credential, and the repository holds none;
  GitHub secret scanning and push protection are on.

## Supported versions

The latest commit on `master`.
