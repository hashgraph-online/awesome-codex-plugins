# Example of a populated finding

The fields are those of the finding template in `SKILL.md`, Output.

```markdown
**[F1] src/auth/login.py:88** Missing rate limiting on /login — CWE-307, OWASP A07
- **Issue:** The login endpoint accepts unlimited attempts per account and per IP.
- **Prerequisites:** Anonymous attacker with a list of known emails; no account needed.
- **Source trace:** `request.json['email']`/`['password']` (login.py:80) → `authenticate()` (login.py:88) with no attempt counter in between.
- **Impact:** An attacker runs credential stuffing at thousands of guesses per minute against known emails.
- **Evidence:** `login.py:88` calls `authenticate(email, password)` directly, no throttle, lockout, or counter check on the path.
- **Reproduction:** Fire 1000× POST /login with one email and a password list; every attempt returns 200/401, never 429 or a lockout.
- **Existing mitigations:** None found — no lockout, throttle, or CAPTCHA on the path.
- **Recommendation:** Add per-account lockout with exponential backoff and per-IP throttling at the gateway.
- **Regression test:** Assert the 6th failed attempt within the window returns 429 (fails today, passes after the lockout lands).
- **Severity:** High
- **Confidence:** High
```
