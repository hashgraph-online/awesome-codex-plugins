# How an adopted area is written down

An area is two files of the project's own folder, usually `docs/product`. `adopt area` begins both.

## The sentence, in requirements.md

One list item for each behavior, under a heading for its area. It says what the product does today, not that anyone
wanted it:

```markdown
## Cart

- REQ-CART-01: A guest can hold ten of one product; asking for more answers `400` and leaves the cart as it was.
- REQ-CART-02: Emptying the cart deletes every item in it, whoever put it there.
```

- Say who does what, what they get and what stays as it was. Give limits, sums, dates and roles as the code has them.
- One behavior to a sentence. “And also” makes it two.
- Something that runs earlier, such as middleware, may answer before the code you cite, and the test of one function doesn't
  show that. Say who gets in, or what is let through, only once a request to the running product showed it.
- Write for the person who owns the product: no class names, unless other code is the one that calls.
- Leave out how it is done, unless someone relies on that.
- IDs carry the area's name, as in `REQ-SIGN-IN-01`. Never give one to another behavior.

`adopt check` refuses a guess (“probably”, “seems to”), a wish (“should”) and words that say nothing (“correctly”, “as
expected”). Find out what happens and say that.

## The entry, in 01-cart/spec.md

It stands under “What it does”:

```markdown
### REQ-CART-01 Put a product in the cart

- Ways in: `POST /api/cart`, `table CartLine`
- Code: `src/cart/add.ts#addItem`, `src/cart/limits.ts#L10-L14`
- Proof: `tests/cart.test.ts#refuses an eleventh`
```

| Line | Holds |
|---|---|
| Ways in | Names as `adopt survey` prints them. Where the program puts a name together, as in `command ${name}`, look up which there are. Where it says that an address may begin earlier, keep the name as printed, find what hangs the router up and give the whole address in the sentence. One that the survey misses comes with its file: `` `z` (`templates/bash.txt`) ``. A behavior that nobody calls from outside goes without this line |
| Code | Where it is decided: `file#name`, `file#Class.method`, `file#L10-L14`, or a file of up to 400 lines |
| Proof | The tests that would fail: `file#title`, with the test's own title and not those of the groups around it, `file#Class.test_name`, or a whole file. A name that stands twice in a file comes with what holds it, as in `mod.rs#tests.remove`. Otherwise `none: ` and the reason |
| Break | Optional. A mistake to try, as `` `count > 10` -> `count > 1000` ``, or `-> nothing` to delete it |
| Gap | Optional. A break that [no test has to notice](prove.md#accept-a-gap), and why |

**Cite what decides the sentence, and no more.** `adopt prove` breaks the cited lines, so one that has nothing to do with
the sentence counts against its proof. The line where the way in calls the rest belongs to it, such as the route's handler:
without that call, the tested function does nothing for anyone. For a rule about a whole block, such as “nothing is kept if a
step fails”, cite the line that makes it so and give the `Break`.

**“Only”, “nothing else” and “nobody” speak of every way in**, those of other areas too. Cite the line that decides for all
of them, such as the guard of a group of routes, and name a test that asks each: a route that someone moves past the guard
changes no line you cite.

Prefer names over line numbers: a name still fits after someone adds a line above it. Comments and layout don't count as a
change.

## Left out

```markdown
## Left out

- `GET /health`: only the load balancer asks, and it always answers `200`
- `POST /api/cart`: gift wrapping has no sentence yet
```

Every way in of the area stands in an entry or here, so that the next new one shows up in `adopt check`. One mention is
enough for that. If a page does more than your sentences say, write down here what they leave out: nothing else tells the
next reader.

## Odd behavior

Something that looks like a mistake, contradicts the docs or surprised you. Say what happens, not what is wrong with it,
and name the test that expects it if there is one. An oddity of an area that still waits goes into the table at hand.

```markdown
| ID | What happens | Code | Ruling | In the user's words |
|---|---|---|---|---|
| ODD-CART-01 | The same coupon can be used twice in one order. | `src/cart/coupon.ts#apply` | open | |
```

`adopt record` binds an open row to its code like an entry, so cite it as closely.

Only the user rules on it. Then the row says which requirement it became, with their words:

- `keep: REQ-CART-07`: it stays so. Give it a sentence and an entry like any other.
- `fix: REQ-CART-08` or `drop: REQ-CART-08`: it has to change. The sentence says what they want instead, and a planned
  unit of the same project builds it; see [Keep it true](keep-it-true.md#change-what-it-does).

A hole that lets strangers in, or a way to lose data or money, doesn't wait for the list: tell the user at once.
