# Checking a position in a browser

## Before

- Private window, signed out, no extensions that change results. A signed-in view shows the user's
  own history; use it only when the user asks for "what I see".
- Accept or reject the consent page the same way every time; it does not change the ranking.
- Desktop and mobile results differ. Check the device the customers use (local services: mostly
  mobile). In a browser, a phone sized view of your own tab is enough; never resize the user's
  window.

## The address

`https://www.google.com/search?q=barber+Krak%C3%B3w&hl=pl&gl=pl&num=10`

- `q`: the phrase, URL encoded.
- `hl`: interface language. `gl`: country. Neither sets the city.
- The city comes from the network or the device location. A phrase with the city in it
  ("barber Kraków") gives nearly the same organic results from anywhere in the country; a phrase
  without it ("barber") depends on where you are. Prefer phrases with the place in them when you
  cannot search from that place, and say so.
- Add `&start=10` for the second page.

## Counting

| Count | Do not count |
|---|---|
| each organic result (title, address, snippet) | ads ("Sponsored") |
| a result with sitelinks: once | the map pack and its businesses |
| an indented second result of the same site: once more | AI Overview and its links |
| | "People also ask", videos, images, "Top stories", forums box |

Write the boxes in order from the top, for example `ads, map pack, AI Overview, PAA`.

## Pace and limits

A few searches with pauses are normal use. Many searches in a row from one network trigger a
CAPTCHA. On a CAPTCHA or an "unusual traffic" page: stop, report what was checked, and suggest
Search Console for the rest, then a manual check by the user in their own browser. Never use a
service that solves CAPTCHAs, a proxy, or a rotating network to get around it.

Google does not always change the address on a block page: judge by the page itself. A block is
a page with "unusual traffic", "nietypowy ruch", "not a robot" or a CAPTCHA box and no results.

## Evidence

Keep for each phrase: the date and time, the address used, and the first result of the site with
its position. A screenshot of your own tab is good evidence when the user wants it.
