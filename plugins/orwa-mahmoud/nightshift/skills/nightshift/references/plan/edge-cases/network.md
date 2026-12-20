# Network — an item that calls an external service or transfers data over a network

## When it applies

The item sends requests to a remote service, receives a streamed response, or depends on DNS, TLS or a proxy to reach another system.

## Cases

- **Request accepted, response lost** — the remote side may have completed a write before the connection drops; a retry must not repeat the side effect.
- **Rate-limited or temporarily unavailable** — a service returns 429 or 503 with retry guidance; the client must respect it without retrying forever.
- **Interrupted response** — the connection closes before the response body is complete, leaving data that must not be treated as a successful result.
- **Endpoint identity fails** — DNS points somewhere unexpected or TLS validation fails; the client must not silently weaken verification to get through.

## Example lines

- WHEN a write is accepted but its response is lost THEN a retry reuses an idempotency key or checks the operation status before sending it again
- WHEN a 429 response includes Retry-After THEN the next attempt waits at least that long and still respects the item's deadline
- WHEN a connection closes before the response body is complete THEN the partial body is not stored or reported as success
- WHEN certificate validation fails THEN the item stops and reports the host and validation error without disabling verification


## References

- [AWS Well-Architected Framework: Make mutating operations idempotent](https://docs.aws.amazon.com/wellarchitected/latest/framework/rel04-bp04.html) - explains retries after timeouts or missing responses and how idempotency prevents duplicate side effects.
- [RFC 6585 section 4](https://www.rfc-editor.org/rfc/rfc6585.html#section-4) and [RFC 9110 section 10.2.3](https://www.rfc-editor.org/rfc/rfc9110.html#section-10.2.3) - define HTTP 429 and the `Retry-After` response field.
- [Google SRE: Addressing Cascading Failures](https://sre.google/sre-book/addressing-cascading-failures/) - documents retry amplification and recommends randomized exponential backoff, bounded retries, and retry budgets.
- [RFC 9112 section 8](https://www.rfc-editor.org/rfc/rfc9112.html#section-8) - requires clients to record prematurely terminated HTTP responses as incomplete.
- [RFC 9525: Service Identity in TLS](https://www.rfc-editor.org/rfc/rfc9525.html) - specifies how clients verify that a TLS certificate identifies the intended service.
- [GitHub Engineering: DNS rebinding attacks explained](https://github.blog/security/application-security/dns-rebinding-attacks-explained-the-lookup-is-coming-from-inside-the-house/) - describes DNS rebinding and the role of TLS identity checks and Host validation.

These references document the failure modes and safeguards represented by the cases above. The examples are generalized test scenarios derived from published standards and engineering guidance, not claims about a particular incident.
