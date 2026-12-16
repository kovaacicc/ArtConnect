import { useCallback, useEffect, useState } from 'react'
import { adminApi, errMsg } from '../../services/adminApi'
import { OPPORTUNITY_STATUS_LABEL, type OpportunityStatus } from '../../types/artist'
import type { AdminOpportunity } from '../../types/admin'
import { Empty, ErrorBox, Loading } from '../../components/artist/ui'
import RemoveDialog from '../../components/admin/RemoveDialog'
import OpportunityDetailModal from '../../components/admin/OpportunityDetailModal'

const fmt = (iso?: string | null) => (iso ? new Date(iso).toLocaleDateString('hr-HR') : '—')

export default function AdminOpportunities() {
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('')
  const [deleted, setDeleted] = useState(false)
  const [items, setItems] = useState<AdminOpportunity[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [target, setTarget] = useState<AdminOpportunity | null>(null)
  const [detailId, setDetailId] = useState<number | null>(null)

  const load = useCallback(() => {
    setLoading(true)
    return adminApi.opportunities
      .list({ status, search: q.trim(), deleted })
      .then((r) => { setItems(r); setError('') })
      .catch((e) => setError(errMsg(e)))
      .finally(() => setLoading(false))
  }, [q, status, deleted])

  useEffect(() => {
    const t = setTimeout(load, 300)
    return () => clearTimeout(t)
  }, [load])

  return (
    <>
      <header className="ac-page-head">
        <h1>Prilike</h1>
        <p className="ac-muted">Sve objavljene prilike. Administrator ih ne može mijenjati, samo ukloniti.</p>
      </header>

      <form className="ac-filters" onSubmit={(e) => e.preventDefault()} role="search">
        <input className="ac-input ac-input--grow" type="search" placeholder="Pretraži po naslovu ili organizatoru" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Pretraga" />
        <select className="ac-input" value={status} onChange={(e) => setStatus(e.target.value)} aria-label="Status">
          <option value="">Svi statusi</option>
          <option value="open">{OPPORTUNITY_STATUS_LABEL.open}</option>
          <option value="closed">{OPPORTUNITY_STATUS_LABEL.closed}</option>
          <option value="selection">{OPPORTUNITY_STATUS_LABEL.selection}</option>
          <option value="finished">{OPPORTUNITY_STATUS_LABEL.finished}</option>
        </select>
        <label className="ac-check">
          <input type="checkbox" checked={deleted} onChange={(e) => setDeleted(e.target.checked)} />
          Samo uklonjene
        </label>
      </form>

      {error && <ErrorBox message={error} />}

      {loading ? <Loading /> : items.length === 0 ? (
        <Empty title={deleted ? 'Nema uklonjenih prilika' : 'Nema prilika za odabrane filtere'} />
      ) : (
        <div className="ac-table-wrap">
          <table className="ac-table">
            <thead>
              <tr>
                <th>Naslov</th><th>Organizator</th><th>Status</th>
                <th>{deleted ? 'Uklonjeno' : 'Rok'}</th>{deleted && <th>Obrazloženje</th>}<th>Radnje</th>
              </tr>
            </thead>
            <tbody>
              {items.map((o) => (
                <tr key={o.id}>
                  <td>{o.title}<small>{o.field_name}</small></td>
                  <td>
                    {o.organizer_name ?? `#${o.organizer_id}`}
                    <div className="ac-badges">
                      {o.organizer_active === false && <span className="ac-badge ac-badge--bad">Blokiran</span>}
                      {o.organizer_approved === false && <span className="ac-badge ac-badge--warn">Neodobren</span>}
                    </div>
                  </td>
                  <td><span className="ac-badge">{OPPORTUNITY_STATUS_LABEL[o.status as OpportunityStatus] ?? o.status}</span></td>
                  <td>{deleted ? fmt(o.deleted_at) : fmt(o.deadline)}</td>
                  {deleted && <td>{o.deletion_reason || '—'}</td>}
                  <td>
                    <div className="ac-actions">
                      <button className="ac-btn ac-btn--small ac-btn--ghost" onClick={() => setDetailId(o.id)}>Detalji</button>
                      {!deleted && <button className="ac-btn ac-btn--small ac-btn--danger" onClick={() => setTarget(o)}>Ukloni</button>}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {detailId !== null && (
        <OpportunityDetailModal
          id={detailId}
          onClose={() => setDetailId(null)}
          onRemove={(o) => { setDetailId(null); setTarget(o) }}
        />
      )}

      {target && (
        <RemoveDialog
          title="Ukloni priliku"
          what={`Uklanjaš priliku: ${target.title}`}
          onClose={() => setTarget(null)}
          onConfirm={async (reason) => { await adminApi.opportunities.remove(target.id, reason); setTarget(null); await load() }}
        />
      )}
    </>
  )
}
