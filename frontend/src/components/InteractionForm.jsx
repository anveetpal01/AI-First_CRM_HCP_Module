import { useDispatch, useSelector } from 'react-redux'
import { saveForm, updateField } from '../store/interactionSlice'

const SENTIMENTS = [
  { value: 'Positive', emoji: '🙂' },
  { value: 'Neutral', emoji: '😐' },
  { value: 'Negative', emoji: '🙁' },
]

const TYPES = ['Meeting', 'Call', 'Visit', 'Conference', 'Virtual']

const chips = (csv) =>
  (csv || '')
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean)

export default function InteractionForm() {
  const dispatch = useDispatch()
  const { current, lastUpdatedFields, saving } = useSelector((s) => s.interaction)

  const set = (field) => (e) => dispatch(updateField({ field, value: e.target.value }))
  const cls = (field) => (lastUpdatedFields.includes(field) ? 'flash' : '')

  return (
    <section className="card form-card">
      <div className="card-title">Interaction Details</div>

      <div className="form-grid">
        <div className="field">
          <label>HCP Name</label>
          <input
            className={cls('hcp_name')}
            value={current.hcp_name}
            onChange={set('hcp_name')}
            placeholder="Search or select HCP…"
          />
        </div>
        <div className="field">
          <label>Interaction Type</label>
          <select
            className={cls('interaction_type')}
            value={current.interaction_type}
            onChange={set('interaction_type')}
          >
            {TYPES.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label>Date</label>
          <input
            type="date"
            className={cls('date')}
            value={current.date}
            onChange={set('date')}
          />
        </div>
        <div className="field">
          <label>Time</label>
          <input
            type="time"
            className={cls('time')}
            value={current.time}
            onChange={set('time')}
          />
        </div>
      </div>

      <div className="field">
        <label>Attendees</label>
        <input
          className={cls('attendees')}
          value={current.attendees}
          onChange={set('attendees')}
          placeholder="Enter names or search…"
        />
      </div>

      <div className="field">
        <label>Topics Discussed</label>
        <textarea
          className={cls('topics_discussed')}
          rows={3}
          value={current.topics_discussed}
          onChange={set('topics_discussed')}
          placeholder="Enter key discussion points…"
        />
      </div>

      <button
        type="button"
        className="voice-btn"
        onClick={() =>
          alert('Demo scope: voice summarization is mocked. Use the AI Assistant chat instead.')
        }
      >
        ✨ Summarize from Voice Note (Requires Consent)
      </button>

      <div className="subsection">
        <div className="subsection-title">Materials Shared / Samples Distributed</div>

        <div className="field">
          <label>Materials Shared</label>
          <input
            className={cls('materials_shared')}
            value={current.materials_shared}
            onChange={set('materials_shared')}
            placeholder="No materials added…"
          />
          {chips(current.materials_shared).length > 0 && (
            <div className="chips">
              {chips(current.materials_shared).map((c) => (
                <span key={c} className="chip">
                  {c}
                </span>
              ))}
            </div>
          )}
        </div>

        <div className="field">
          <label>Samples Distributed</label>
          <input
            className={cls('samples_distributed')}
            value={current.samples_distributed}
            onChange={set('samples_distributed')}
            placeholder="No samples added…"
          />
          {chips(current.samples_distributed).length > 0 && (
            <div className="chips">
              {chips(current.samples_distributed).map((c) => (
                <span key={c} className="chip">
                  {c}
                </span>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="field">
        <label>Observed/Inferred HCP Sentiment</label>
        <div className={`sentiment-row ${cls('sentiment')}`}>
          {SENTIMENTS.map((s) => (
            <label
              key={s.value}
              className={`sentiment-pill ${current.sentiment === s.value ? 'active ' + s.value.toLowerCase() : ''}`}
            >
              <input
                type="radio"
                name="sentiment"
                value={s.value}
                checked={current.sentiment === s.value}
                onChange={set('sentiment')}
              />
              <span>
                {s.emoji} {s.value}
              </span>
            </label>
          ))}
        </div>
      </div>

      <div className="field">
        <label>Outcomes</label>
        <textarea
          className={cls('outcomes')}
          rows={2}
          value={current.outcomes}
          onChange={set('outcomes')}
          placeholder="Key outcomes or agreements…"
        />
      </div>

      <div className="field">
        <label>Follow-up Actions</label>
        <textarea
          className={cls('follow_up_actions')}
          rows={2}
          value={current.follow_up_actions}
          onChange={set('follow_up_actions')}
          placeholder="Enter next steps or tasks…"
        />
      </div>

      {chips(current.ai_suggested_followups.replace(/\n/g, ',')).length > 0 && (
        <div className="field">
          <label>AI Suggested Follow-ups</label>
          <ul className="ai-suggestions">
            {current.ai_suggested_followups
              .split('\n')
              .filter(Boolean)
              .map((s) => (
                <li key={s}>+ {s}</li>
              ))}
          </ul>
        </div>
      )}

      <button
        type="button"
        className="save-btn"
        disabled={saving || !current.hcp_name.trim()}
        onClick={() => dispatch(saveForm())}
      >
        {saving ? 'Saving…' : 'Save Interaction'}
      </button>

      {current.id && <div className="record-badge">Saved as interaction #{current.id}</div>}
    </section>
  )
}
