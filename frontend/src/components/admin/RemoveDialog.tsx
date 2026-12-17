import { useState } from 'react'
import { Modal, ErrorBox } from '../artist/ui'
import { errMsg } from '../../services/adminApi'

/** Dijalog za uklanjanje sadržaja: obrazloženje je obavezno (backend inače vraća 400). */
export default function RemoveDialog({ title, what, onConfirm, onClose }: {
  title: string
  what: string
  onConfirm: (reason: string) => Promise<void>
  onClose: () => void
}) {
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    try { await onConfirm(reason.trim()) } catch (err) { setError(errMsg(err)); setBusy(false) }
  }

  return (
    <Modal title={title} onClose={onClose}>
      <form className="ac-form" onSubmit={submit}>
        <div className="ac-note ac-note--bad">
          <strong>{what}</strong>
          <p className="ac-small">Sadržaj nestaje svima, uključujući autora, ali ostaje u bazi s obrazloženjem.</p>
        </div>
        <label>Obrazloženje (obavezno)
          <textarea className="ac-input" rows={3} required value={reason} onChange={(e) => setReason(e.target.value)} />
        </label>
        {error && <ErrorBox message={error} />}
        <div className="ac-row ac-row--end">
          <button type="button" className="ac-btn ac-btn--ghost" onClick={onClose}>Odustani</button>
          <button className="ac-btn ac-btn--primary" disabled={!reason.trim() || busy}>{busy ? 'Uklanjam…' : 'Ukloni'}</button>
        </div>
      </form>
    </Modal>
  )
}
