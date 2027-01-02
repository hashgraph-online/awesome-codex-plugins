import { marked, type Token, type Tokens } from 'marked'
import type { ReactNode } from 'react'

function inline(tokens: Token[] | undefined): ReactNode {
  if (!tokens) throw new Error('Missing formatted text')
  return tokens.map((token, i) => {
    switch (token.type) {
      case 'text':
      case 'escape':
        return token.text
      case 'strong':
        return <strong key={i}>{inline(token.tokens)}</strong>
      case 'em':
        return <em key={i}>{inline(token.tokens)}</em>
      case 'link':
        return (
          <span className="record" key={i}>
            {inline(token.tokens)}
          </span>
        )
      case 'codespan':
        return <code key={i}>{token.text}</code>
      case 'br':
        return <br key={i} />
      default:
        throw new Error('Unsupported formatting')
    }
  })
}

type Exchange = { question: string; reply: string; actions?: { shown: unknown[]; omitted: number } }

function valueClass(text: string) {
  const value = text.replaceAll('**', '').trim()
  return value.length <= 10 && /^[+−-]?\d[\d,.]*%?$/.test(value) ? 'value number' : 'value'
}

export default function Report({ question, reply, actions }: Exchange) {
  if (actions?.shown.length || actions?.omitted) return null
  const blocks = marked.lexer(reply).filter((t) => t.type !== 'space')
  if (!blocks.some((t) => t.type === 'table')) return null
  try {
    return (
      <article>
        <p className="ask">{question}</p>
        {blocks.map((block, i) => {
          if (block.type === 'paragraph') return <p key={i}>{inline(block.tokens)}</p>
          if (block.type !== 'table') throw new Error('Unsupported report')
          const { header, rows } = block as Tokens.Table
          const labels = header.map((cell) => inline(cell.tokens))
          return (
            <table key={i} className={labels.length >= 4 ? 'wide' : ''}>
              <thead>
                <tr>
                  {labels.map((label, j) => (
                    <th key={j} scope="col">
                      {label}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map((row, j) => (
                  <tr key={j}>
                    <th scope="row">{inline(row[0].tokens)}</th>
                    {row.slice(1).map((cell, k) => (
                      <td key={k}>
                        <span className="metric" aria-hidden="true">
                          {labels[k + 1]}
                        </span>
                        <span className={valueClass(cell.text)}>{inline(cell.tokens)}</span>
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          )
        })}
      </article>
    )
  } catch {
    return null
  }
}
