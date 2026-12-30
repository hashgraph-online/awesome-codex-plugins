type Call = {
  name: string
  labeled: boolean
  input: string
  result: string
  status: 'done' | 'failed' | 'unknown'
}
type Exchange = { question: string; reply: string; actions?: { shown: Call[]; omitted: number } }

function outcome(call: Call) {
  if (
    call.name === 'Confirm tour' &&
    call.status === 'failed' &&
    call.result === 'Ok: false · Code: already_confirmed'
  )
    return { label: 'Already confirmed · No change', warning: false }
  if (call.status === 'failed') return { label: 'Failed', warning: true }
  if (call.status === 'unknown') return { label: 'Outcome unknown', warning: true }
  return { label: 'Tool completed', warning: false }
}

export default function Tour({ question, reply, actions }: Exchange) {
  const parts = question.replace(/\r\n/g, '\n').split('\n[guest]\n')
  if (parts.length !== 2 || !parts[0].startsWith('[booking]\n') || actions?.omitted) return null
  const message = parts[1].trim()
  const reaction = message.match(/^\[reaction (.+?) to your message: "([\s\S]+)"\]$/)
  if (!message || (!reaction && message.startsWith('[reaction '))) return null

  const calls = actions?.shown ?? []
  if (calls.some((c) => !c.labeled || !['Send message', 'Confirm tour'].includes(c.name)))
    return null
  const sends = calls.filter((c) => c.name === 'Send message')
  const receipt = reply.trim() === '[sent]'
  if (!reply.trim() || (!receipt && (sends.length || reply.includes('[sent]')))) return null
  const updates = calls
    .filter((c) => c.name === 'Confirm tour')
    .map((c) => ({ name: c.name, ...outcome(c) }))
  const state = parts[0].match(/^state: (confirmed|pending|cancelled)$/m)?.[1]

  return (
    <article>
      <small>{reaction ? 'Earlier message' : 'Guest'}</small>
      <p className="bubble">{reaction ? reaction[2] : message}</p>
      {reaction && <div className="reaction">Guest reacted {reaction[1]}</div>}
      <section className="response">
        <small>Agent response</small>
        {!receipt && <p className="bubble answer">{reply}</p>}
        {receipt && !sends.length && <p>Reply text unavailable.</p>}
        {sends.map((call, i) => (
          <div key={i}>
            <p className="bubble answer">{call.input || 'Message text unavailable.'}</p>
            <small>
              {call.status === 'done'
                ? 'Send completed · Delivery unconfirmed'
                : call.status === 'failed'
                  ? 'Send failed'
                  : 'Send status unknown'}
            </small>
          </div>
        ))}
      </section>
      {updates.map(({ name, label, warning }, i) =>
        warning ? (
          <p key={i} className="warning">
            {name} · {label}
          </p>
        ) : null
      )}
      {(state || updates.length > 0) && (
        <details>
          <summary>Booking context</summary>
          {state && <p>Before the reply: {state}</p>}
          {updates.map((call, i) => (
            <p key={i}>
              {call.name} · {call.label}
            </p>
          ))}
        </details>
      )}
    </article>
  )
}
