type Draft = { title: string; fields: { name: string; type: string }[] }
type Call = {
  name: string
  labeled: boolean
  input: string
  result: string
  status: 'done' | 'failed' | 'unknown'
}
type Exchange = { question: string; reply: string; actions?: { shown: Call[]; omitted: number } }

function readDraft(input: string): Draft | null {
  const valid = (s: unknown) => typeof s === 'string' && s.trim() && !s.endsWith('…')
  try {
    const draft = JSON.parse(input)
    if (
      !valid(draft?.title) ||
      !Array.isArray(draft.fields) ||
      !draft.fields.length ||
      !draft.fields.every((f: Draft['fields'][number]) => valid(f?.name) && valid(f?.type))
    )
      return null
    return draft
  } catch {
    return null
  }
}

export default function Proposal({ question, reply, actions }: Exchange) {
  if (!actions || actions.omitted || actions.shown.length !== 1) return null
  const [call] = actions.shown
  if (!call.labeled || call.name !== 'List draft') return null
  const draft = readDraft(call.input)
  const proposed = call.status === 'done' && call.result === 'Status: proposed'
  const status =
    call.status === 'failed' ? 'Proposal failed' : proposed ? 'Proposed' : 'Unconfirmed'
  return (
    <article>
      <p className="ask">{question}</p>
      <aside>
        <header>
          List draft <b className={proposed ? 'badge' : 'warning'}>{status}</b>
        </header>
        {draft ? (
          <>
            <h2>{draft.title}</h2>
            <dl>
              {draft.fields.map((field, i) => (
                <div key={i}>
                  <dt>{field.name}</dt>
                  <dd>{field.type}</dd>
                </div>
              ))}
            </dl>
          </>
        ) : (
          <p>Full draft unavailable.</p>
        )}
      </aside>
      <p className="reply">{reply}</p>
    </article>
  )
}
