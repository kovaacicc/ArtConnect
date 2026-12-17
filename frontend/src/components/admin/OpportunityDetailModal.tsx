import { useEffect, useState } from 'react'
import { ErrorBox, Loading, Modal } from '../artist/ui'
import { adminApi, errMsg } from '../../services/adminApi'
import { formatDate, formatDateTime, formatEventTime } from '../opportunities/format'
import { OPPORTUNITY_STATUS_LABEL, type OpportunityStatus } from '../../types/artist'
import { TYPE_LABELS, type OpportunityType } from '../../types/opportunity'
import type { AdminOpportunity } from '../../types/admin'

/** UC-16: admin pregledava cijelu priliku prije nego što je ukloni. */
export default function OpportunityDetailModal({ id, onClose, onRemove }: {
  id: number
  onClose: () => void
  onRemove: (o: AdminOpportunity) => void
}) {
  const [o, setO] = useState<AdminOpportunity | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    adminApi.opportunities.get(id).then(setO).catch((e) => setError(errMsg(e)))
  }, [id])

  return (
    <Modal title="Detalji prilike" onClose={onClose}>
      {!o ? (error ? <ErrorBox message={error} /> : <Loading />) : (
        <div className="ac-form">
          <div>
            <div className="ac-badges">
              <span className="ac-badge">{TYPE_LABELS[o.type as OpportunityType] ?? o.type}</span>
              <span className="ac-badge">{OPPORTUNITY_STATUS_LABEL[o.status as OpportunityStatus] ?? o.status}</span>
              {o.field_name && <span className="ac-badge">{o.field_name}</span>}
            </div>
            <h3 style={{ margin: '0.5rem 0 0.25rem' }}>{o.title}</h3>
            <p className="ac-muted ac-small">
              {o.organizer_name}
              {o.organizer_active === false && ' · organizator blokiran'}
              {o.organizer_approved === false && ' · organizator neodobren'}
            </p>
          </div>

          {o.deleted_at && (
            <div className="ac-note ac-note--bad">
              <strong>Uklonjeno {formatDateTime(o.deleted_at)}</strong>
              <p className="ac-small">{o.deletion_reason || '—'}</p>
            </div>
          )}

          <p className="ac-prose" style={{ whiteSpace: 'pre-wrap' }}>{o.description || 'Bez opisa.'}</p>

          <dl className="ac-meta ac-meta--stack">
            <div><dt>Rok za prijavu</dt><dd>{o.deadline ? formatDate(o.deadline) : 'Nema roka'}</dd></div>
            <div><dt>Događanje</dt><dd>{formatEventTime(o.starts_at ?? null, o.ends_at ?? null)}</dd></div>
            <div><dt>Mjesto</dt><dd>{o.address || 'Nije navedeno'}</dd></div>
            {o.age_criteria && <div><dt>Dob ili drugi kriterij</dt><dd>{o.age_criteria}</dd></div>}
            {o.reward && <div><dt>Nagrada / naknada</dt><dd>{o.reward}</dd></div>}
            <div><dt>Objavljeno</dt><dd>{formatDateTime(o.published_at ?? null)}</dd></div>
          </dl>

          <div className="ac-row ac-row--end">
            <button type="button" className="ac-btn ac-btn--ghost" onClick={onClose}>Zatvori</button>
            {!o.deleted_at && (
              <button type="button" className="ac-btn ac-btn--danger" onClick={() => onRemove(o)}>Ukloni priliku</button>
            )}
          </div>
        </div>
      )}
    </Modal>
  )
}
