import { useState, type FormEvent } from 'react'
import { Modal, ErrorBox } from '../artist/ui'
import { errMsg } from '../../services/artistApi'
import { applicationsApi } from '../../services/applicationsApi'
import type { OrganizerApplication } from '../../types/application'

export type Decision = 'accept' | 'reject' | 'request_info'

const TEXT: Record<Decision, { title: string; button: string; label?: string; hint: string }> = {
  accept: {
    title: 'Prihvatiti prijavu?',
    button: 'Prihvati',
    hint: 'Umjetnik će vidjeti da je prijava prihvaćena. Odluka je konačna.',
  },
  reject: {
    title: 'Odbiti prijavu?',
    button: 'Odbij',
    label: 'Razlog odbijanja (nije obavezan)',
    hint: 'Umjetnik će vidjeti da je prijava odbijena i razlog, ako ga upišete. Odluka je konačna.',
  },
  request_info: {
    title: 'Zatražiti dopunu?',
    button: 'Zatraži dopunu',
    label: 'Što umjetnik treba dostaviti',
    hint: 'Prijava prelazi u status „Potrebna dopuna”. Kad umjetnik pošalje dopunu, vraća se u pregled.',
  },
}

/** Potvrda odluke o prijavi: prihvaćanje, odbijanje s razlogom ili zahtjev za dopunom (F-014, F-015). */
export default function DecisionDialog({ application, decision, onClose, onDone }: {
  application: OrganizerApplication
  decision: Decision
  onClose: () => void
  onDone: (updated: OrganizerApplication) => void
}) {
  const t = TEXT[decision]
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const textRequired = decision === 'request_info'

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (textRequired && !text.trim()) {
      setError('Opišite što umjetnik treba dostaviti.')
      return
    }
    setBusy(true)
    setError('')
    try {
      const updated =
        decision === 'accept' ? await applicationsApi.accept(application.id)
        : decision === 'reject' ? await applicationsApi.reject(application.id, text.trim())
        : await applicationsApi.requestInfo(application.id, text.trim())
      onDone(updated)
    } catch (err) {
      setError(errMsg(err))
      setBusy(false)
    }
  }

  return (
    <Modal title={t.title} onClose={onClose}>
      <form className="ac-form" onSubmit={submit} noValidate>
        <p><strong>{application.artist.name}</strong></p>
        <p className="ac-muted ac-small">{t.hint}</p>
        {t.label && (
          <label>{t.label}
            <textarea className="ac-input" rows={4} value={text} onChange={(e) => setText(e.target.value)} required={textRequired} />
          </label>
        )}
        {error && <ErrorBox message={error} />}
        <div className="ac-row ac-row--end">
          <button type="button" className="ac-btn ac-btn--ghost" onClick={onClose}>Odustani</button>
          <button className={`ac-btn ${decision === 'reject' ? 'ac-btn--danger' : 'ac-btn--primary'}`} disabled={busy}>
            {busy ? 'Spremam…' : t.button}
          </button>
        </div>
      </form>
    </Modal>
  )
}
