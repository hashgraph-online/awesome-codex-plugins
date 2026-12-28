# Security Policy

[По-русски](#по-русски)

## Supported versions

ru-text ships as a rolling latest version; security fixes land on the most recent release.
Please upgrade to the latest version before reporting.

| Version | Supported |
|---|---|
| Latest release | ✅ |
| Older releases | ❌ |

## What this plugin is

ru-text is a set of Markdown files — three skills, their reference files, and plugin manifests.
It collects no data, makes no network requests, and ships no code that runs on your machine (see
[PRIVACY_POLICY.md](PRIVACY_POLICY.md)); the scripts under `tools/` check this repository and
are never run by the skills. The realistic security surface is therefore the text itself: the
skills are instructions an AI agent follows, so the main risk is a malicious or mistaken edit
— an instruction that makes the agent read, send or change something the user did not ask for —
reaching users through a pull request. Every change is reviewed before merge.

## Reporting a vulnerability

Please report security issues privately — do not open a public issue.

- Preferred: GitHub [private vulnerability reporting](https://github.com/talkstream/ru-text/security/advisories/new) (Security → Report a vulnerability).
- Or email [security@ru-text.org](mailto:security@ru-text.org).

Include the affected file or rule, a description of the issue, and steps to reproduce if applicable.

## What to expect

This is a best-effort, single-maintainer project. You can expect an acknowledgment within a few
days and a fix or response as soon as the issue is confirmed. Thank you for helping keep ru-text
and its users safe.

## По-русски

О проблемах безопасности пишите не в открытых обращениях, а приватно: через
[закрытую форму GitHub](https://github.com/talkstream/ru-text/security/advisories/new)
(Security → Report a vulnerability) или на [security@ru-text.org](mailto:security@ru-text.org).
Укажите файл или правило, опишите проблему и, если можно, как её воспроизвести. Проект ведёт
один человек: ответ — в течение нескольких дней, исправление — как только проблема подтвердится.
