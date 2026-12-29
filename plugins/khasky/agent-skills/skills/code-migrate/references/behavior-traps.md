# Behavior traps

Code that reads the same in two stacks can give two answers. Walk the rows against the pair at hand, mark those the code touches, and give each marked row at least one input in the comparison. Confirm the behavior in the documentation of the exact versions, or by running a line in each: what is remembered about a language is often true of another version of it.

## Numbers

| Trap | What differs | Input that shows it |
| --- | --- | --- |
| Integer size | Wraps, stops with an error, saturates, or grows without limit | Largest and smallest value, plus and minus one |
| Division and remainder | Rounds toward zero or down; the sign of the remainder | A negative number on either side |
| Division by zero | Error, infinity or a not-a-number value | Zero as an integer and as a float |
| Rounding | Half to even or half away from zero | 0.5, 1.5, 2.5 and their negatives |
| Float to text | Number of digits, exponent form, a trailing `.0` | 0.1 + 0.2, a very large value, a very small one |
| Sums of floats | Order of addition, fused operations, vectorized loops | A long list of mixed magnitudes |
| Money | A decimal type on one side and a float on the other | Many small amounts, then a total |
| Large identifiers | Precision lost where every number is a double | An integer above 2 to the 53rd |

## Text

| Trap | What differs | Input that shows it |
| --- | --- | --- |
| Length and index | Bytes, code units, code points or visible characters | An emoji, a letter with a combining accent |
| Upper and lower case | Depends on the locale, or does not | Turkish dotted and dotless i, German sharp s |
| Comparison and sorting | Byte order or the rules of a language | Mixed case, accents, digits inside words |
| Invalid encoding | Error, replacement character or silent loss | A cut-off multi-byte sequence |
| Trimming and splitting | Which characters count as space; trailing empty parts | A non-breaking space, a string that ends in the separator |
| Regular expressions | Lookbehind, greediness, what `$` and `\d` match | A newline at the end, non-Latin digits |
| Line endings | Translated on read or write, or not | A file with both kinds |

## Collections

| Trap | What differs | Input that shows it |
| --- | --- | --- |
| Map and set order | Insertion, sorted, or random on every run | Iteration whose order reaches the output |
| Sort stability | Equal items keep their order or do not | Two records with the same key |
| Equality and keys | By value or by identity | Two equal objects used as one key |
| Copy or reference | Assignment shares the data or duplicates it | A change made after assigning or passing |
| Out of range | Error, empty value, or wraps from the end | Index equal to the length, and -1 |
| Changing while iterating | Error, skipped items or undefined | Removal inside the loop |
| Lazy evaluation | Side effects happen later, or never | A sequence that is built and not consumed |

## Missing values and errors

| Trap | What differs | Input that shows it |
| --- | --- | --- |
| Null, undefined, absent, zero value | One, two or three different states | A field left out, and one set to null |
| Truthiness | What counts as false | 0, an empty string, an empty list |
| Error path | Exception, returned value or process exit | Each failure a caller can catch |
| Partial work | What was already written when the error came | A failure halfway through a batch |
| Cleanup | Runs at scope exit, at collection or only when called | An early return while a file is open |

## Time

| Trap | What differs | Input that shows it |
| --- | --- | --- |
| Resolution | Seconds, milliseconds, microseconds | A round trip through storage |
| Zones | A time with no zone read as local or as UTC | A machine set to another zone |
| Daylight saving | A local hour that is missing or happens twice | Both change dates |
| Month and weekday numbers | Start from 0 or 1; first day of the week | January, Sunday |
| Parsing | Lenient or strict; two-digit years | 31 February, 01/02/03 |

## Concurrency and runtime

| Trap | What differs | Input that shows it |
| --- | --- | --- |
| Shared state | Safe by a global lock or an event loop on one side only | The same action many times at once |
| Order of async work | Guaranteed, or only usual | Two tasks that finish in the opposite order |
| Cancellation and timeouts | Stops the work, or only the waiting | A slow call with a short limit |
| Process model | State lives for one request or for the whole process | Two requests in a row |
| Random numbers | Another generator for the same seed | Any seeded result: port the generator, or record its values |

## Data that leaves the process

| Trap | What differs | Input that shows it |
| --- | --- | --- |
| JSON | Key order, escaping, number form, null or omitted | A record with every field, and one with none |
| Dates on the wire | Precision, zone suffix | One time value in each format used |
| Hashes and signatures | Computed over text that is no longer identical | A signature made by the old version, checked by the new |
| Binary layout | Byte order, padding, integer width | A file written by one version and read by the other |
| Database driver | Type mapping, default transaction level, empty string or null | A decimal, a time and an empty string, written and read back |

## Frameworks

Moving between frameworks changes what happens around the code rather than in it. Compare these for each route, command or screen:

- Order of middleware, filters and hooks, and which of them run when one fails.
- Defaults: body size limit, timeouts, compression, cookie flags, CORS, caching headers, escaping in templates.
- Validation: which fields are coerced, which extra ones are dropped, the shape and status of the error.
- Routing: trailing slash, letter case, encoded characters, which of two matching routes wins.
- What is created once for each request and what is shared.
- What the old framework did without being asked. Read its defaults for the version in use, since none of it shows in the code being ported.
