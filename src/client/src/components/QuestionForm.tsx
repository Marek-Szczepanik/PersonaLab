import { sampleQuestionGroups } from '../constants/sampleQuestions'
import type { QuestionFormProps } from '../types/FormTypes'

/** Odešle neprázdnou otázku, nabídne ukázkové otázky a během generování zabrání změně zadání. */
export default function QuestionForm({ question, onChange, onSubmit, onStop, busy, canSubmit }: QuestionFormProps) {
  return (
    <form className="question-form" onSubmit={event => { event.preventDefault(); if (canSubmit) onSubmit() }}>
      <div className="question-heading">
        <label htmlFor="question">Otázka</label>
        <select
          className="sample-select"
          aria-label="Vložit ukázkovou otázku"
          value=""
          disabled={busy}
          onChange={event => { if (event.target.value) onChange(event.target.value) }}
        >
          <option value="">Ukázková otázka…</option>
          {sampleQuestionGroups.map(group => (
            <optgroup key={group.label} label={group.label}>
              {group.questions.map(text => <option key={text} value={text}>{text}</option>)}
            </optgroup>
          ))}
        </select>
      </div>
      <div className="question-input-row">
        <textarea
          id="question"
          placeholder="Napište otázku…"
          rows={2}
          maxLength={20000}
          disabled={busy}
          value={question}
          onChange={event => onChange(event.target.value)}
        />
        {busy
          ? <button key="stop" type="button" className="secondary-button" onClick={event => { event.preventDefault(); onStop() }}>Zastavit</button>
          : <button key="submit" type="submit" className="primary-button" disabled={!canSubmit}>Odeslat</button>}
      </div>
    </form>
  )
}
