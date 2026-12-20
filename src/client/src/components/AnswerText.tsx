import Markdown from 'react-markdown'
import type { AnswerTextProps } from '../types/ComparisonTypes'

/** Obrázky z odpovědi nevykreslujeme, aby prohlížeč nestahoval cizí adresy. */
const disallowedElements = ['img']

/** Vykresluje text odpovědi jako Markdown; HTML z modelu se nevykonává, ale zobrazí jako text. */
export default function AnswerText({ text }: AnswerTextProps) {
  return (
    <div className="answer-text">
      <Markdown
        disallowedElements={disallowedElements}
        components={{ a: ({ href, children }) => <a href={href} target="_blank" rel="noopener noreferrer">{children}</a> }}
      >
        {text}
      </Markdown>
    </div>
  )
}
