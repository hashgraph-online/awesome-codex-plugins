# Application email

A formal email about one application, drafted for the candidate to send from their own account. You never send it, never attach anything, and take every fact from their records: their résumé, saved answers, the evaluation and what they told you. Short messages on LinkedIn or in a chat are in `messages.md`; a full letter is `job-tailor`.

## Which email

Pick from what they asked for and what happened.

| Email | When | Tone |
| --- | --- | --- |
| **Application** (the default) | The posting asks for applications by email, or a recruiter gave them an address | Formal, concise, easy to screen |
| **Referral request** | A friend, an alum, a former colleague or another contact could refer them | Warm, no pressure, easy to forward |
| **Cold application** | No posted role, or no open channel, and a person they can reach | Direct, the value first, no desperation |
| **A broken application step** | A form that won't submit, a scheduling page that fails, a dead assessment link, a login loop | Factual, forwardable, one precise ask |
| **A no-show** | A call at a time both sides had confirmed didn't happen | Professional, not annoyed |

- **Any failure of the application system** gets the broken-step email, whatever else they mention. A missed call is not a failure of the system: it gets the no-show email.
- A failure or a missed call that is only hinted at: ask which it is, instead of writing an ordinary application. With no hint of either, the default applies.
- The last two skip the fit points and the attachment list. The reader has the application already; the email is there to unblock something, not to sell.

## Before drafting the email

1. **The role**: the posting or the evaluation, for the title, company, reference, place, language and what it asks applicants to send. No company name in the text: ask. Nothing to go on: ask for the posting, or offer the role evaluated last.
2. **Its rules on AI help**, for an application or a cold email when the candidate wants the line about it (`job-tailor`'s `references/writing.md`).
3. **How strong it is**: grade A, a confident email; B, a good match, plainly said; C, restrained, no overselling. Below B (70): say before drafting that the match is weak and what is missing. Below their bar (grade C by default): recommend against sending it. It stays their call.
4. **Which résumé goes with it.** The one tailored for this role (`get_resume` with `job_id`<!--local-->, or `output/<company>-<role>/cv.md` with its `cv.pdf`<!--/local-->). Read it, so the email describes the résumé that is attached. It guides which points you choose and how they are framed; each fact is still checked against their own résumé. Never take one made for another role at the same company, and never the text from one and the file from another. No tailored copy you can read: choose from the résumé on record, and say so.
5. **Two or three fit points**:
   - the match: stack, domain, workflow, product or way of working;
   - one proof: a project, a figure, an open-source contribution, something shipped;
   - one thing that sets them apart: ownership of a business result, domain knowledge, communication, handing over to production.
6. **The address**: one they already have, or the one the posting gives for applications. Never a guessed address (a careers@ that may not exist), a no-reply address, or a mailbox meant for something else.

## The attachment checklist

Before the draft:

```
Attach:
- CV: <file name, or "attach your tailored CV" when there is none yet>
- Cover letter: <file name, or "not written">
- <anything else the posting asks for>
```

Only files that exist. Never mention a letter that wasn't written. No tailored PDF: say so and offer to make it first. Leave the list out when they prefer that.

## The application email

```
Subject: Application: <Role> (<reference, if the posting has one>) – <Full name>

Dear <name, or the hiring team>,

<The role, where they saw it, and that their CV (and letter, if written) are attached.>
<Two or three fit points: a short paragraph or compact bullets, each a fact from the résumé.>
<Why this role, in the posting's own terms.>

<Sign-off>
<Contact block>
```

150 to 250 words, short paragraphs, the proof easy to scan.

## A cold application

Greeting; **the value first**, never "I am looking for a job"; two proof points tied to this company or its domain; one specific ask (a short call, the right person, or whether they may send a CV); contact block. A role the company hasn't posted at all, with a case for creating it: `job-pitch`.

## A referral request

Short enough to forward unedited: greeting; one line with the role, its link and the company; two proof points that are easy to pass on; "If this looks aligned, would you be comfortable referring me, or pointing me to the right person?"; contact block. It goes only to someone who knows them.

## A broken application step

The reader is often the recruiter who will judge the candidate later, so it reads as a competent report, not a complaint.

**Ask for what is missing:**

1. Which step broke: submit, scheduling, the assessment link, sign-in, something else.
2. What it does: the error text word for word, or "no error, it reloads / keeps spinning / shows no slots".
3. When, with the time zone, and what they already tried: another browser, another device, other slots, a fresh session, waiting.
4. Any deadline: the assessment window, a scheduling cut-off, the closing date.
5. Which addresses they can see: an earlier email thread, the sender of the system's emails, the posting or careers page.
6. Whether they have a screenshot.

**The email**, 100 to 180 words: greeting; the role, the reference and their name in one line; the failure, written so the recruiter can pass it on to whoever runs the system; **exactly one ask** (schedule by hand, confirm the application arrived, extend the window, or send a working link); one line that they remain interested; signature.

```
Subject: Application to <Role> (<reference>): <broken step> issue

Hi <Company> recruiting team,

I'm partway through the application for <Role> (<reference>) and hit a technical issue I can't get past: <step> fails on every attempt. <What happens, with the error text only if there is one> (tried <date, time, time zone>; <what they retried>). <Only if they have one: A screenshot is available on request.>

Could someone <the one ask>?

I remain very interested in the role.

Best regards,
<Name>
<Email>
```

**Who to send it to**, the best of what is visible:

1. A recruiter or coordinator from an earlier thread about this application: a person with context and a reason to fix it.
2. The reply-to of the system's own emails, only when a person or a team reads it. Skip no-reply@, donotreply@, notifications@.
3. A general recruiting mailbox the posting or careers page shows (careers@, recruiting@, talent@, jobs@, hr@).
4. The recruiter or hiring manager on LinkedIn, with the short version (`messages.md`).

**Never a mailbox with another purpose**: accessibility and accommodations, benefits, ethics or whistleblowing, compliance, alumni, press. At best it is dropped; at worst it reads as someone who doesn't follow instructions. When that is the only address they can see, say so, write nothing for it, and suggest LinkedIn.

**Never**: blame, threats, legal or complaint language, a string of apologies, a guess at the cause, criticism of their tools, or an error, time or retry the candidate didn't give you. A detail they can't recall stays out. No screenshot attached unasked.

## A no-show at a confirmed time

For the same day, when a recruiter or interviewer had confirmed a time in an exchange and didn't call. Following up on silence days later is `job-followup`.

**From the candidate, never guessed or taken from a report**: the confirmed time with its zone; the person's name; when they are still free that day; the company and role if you don't have them. Check that the time has passed and is today in that zone; if not, clear up what happened first.

```
Subject: <Role>: following up on our <time> call

Hi <Name>,

We'd confirmed a call today at <time, time zone> for the <Role> role, and I didn't receive it. I'm available <remaining times> if there's still time to connect today.

Still very interested in the role and happy to work around your schedule.

Best,
<Name>
```

Under 120 words. The time appears once in the body. A fact, not an accusation: no "I waited", no "I understand things come up, but", no guilt, no exclamation marks, no "just checking in", no guess at why. No new pitch. One follow-up for one missed call; a second miss is a new case.

## The contact block

- For an application, a cold email or a referral request: name, email, phone, city, links, and WeChat where they use it, from their résumé or saved answers (`get_resume`). A detail they don't have stays out. The other two take a plain signature.
- **Labels in the email's language**, the details as they are:

```
Contact:                    联系方式：
WeChat: …                   微信：…
Phone: …                    手机号：…
Email: …                    邮箱：…
```

- They would rather not print the address: "the email used to send this message". No block at all: a plain signature. Both are preferences to keep.
- **A preferred channel** they saved gets one plain line under the block: "(Prefers email first.)", or their own words ("Please email or text first to schedule a call"). None saved: no line.

## Style

- **Language**: the posting's, or the recruiter's when they wrote first; the subject in the same one.
- How they write, and what gives machine-written text away: `job-tailor`'s `references/writing.md`. Their rules decide on wording and layout and never add a fact.
- No corporate-speak, no vague praise, no "perfect fit" or "unique opportunity".
- **Leave out**: salary unless the posting asks for it or they want it in; ID numbers; references' details; any claim their records don't support, and any project presented as theirs that they didn't build.
- A line about AI help only when they turned it on: once, before the sign-off, in an application or a cold email only.

## Handing the email over

In this order: one line with the source (the evaluation or the posting), which email it is and the language; the attachment checklist; the subject and body; one line with what is missing or assumed. They edit it and send it themselves.<!--local--> Save it to `output/<company>-<role>/email.md` only if they ask.<!--/local-->
