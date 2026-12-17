import { useCallback, useEffect, useState } from 'react'
import { adminApi, errMsg } from '../../services/adminApi'
import type { AdminArtwork } from '../../types/admin'
import { Empty, ErrorBox, Loading } from '../../components/artist/ui'
import RemoveDialog from '../../components/admin/RemoveDialog'

const fmt = (iso?: string | null) => (iso ? new Date(iso).toLocaleDateString('hr-HR') : '—')

export default function AdminArtworks() {
  const [q, setQ] = useState('')
  const [deleted, setDeleted] = useState(false)
  const [items, setItems] = useState<AdminArtwork[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [target, setTarget] = useState<AdminArtwork | null>(null)

  const load = useCallback(() => {
    setLoading(true)
    return adminApi.artworks
      .list({ search: q.trim(), deleted })
      .then((r) => { setItems(r); setError('') })
      .catch((e) => setError(errMsg(e)))
      .finally(() => setLoading(false))
  }, [q, deleted])

  useEffect(() => {
    const t = setTimeout(load, 300)
    return () => clearTimeout(t)
  }, [load])

  return (
    <>
      <header className="ac-page-head">
        <h1>Djela</h1>
        <p className="ac-muted">Sva djela svih umjetnika, i privatna. Administrator ih ne može mijenjati, samo ukloniti.</p>
      </header>

      <form className="ac-filters" onSubmit={(e) => e.preventDefault()} role="search">
        <input className="ac-input ac-input--grow" type="search" placeholder="Pretraži po naslovu djela ili umjetniku" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Pretraga" />
        <label className="ac-check">
          <input type="checkbox" checked={deleted} onChange={(e) => setDeleted(e.target.checked)} />
          Samo uklonjena
        </label>
      </form>

      {error && <ErrorBox message={error} />}

      {loading ? <Loading /> : items.length === 0 ? (
        <Empty title={deleted ? 'Nema uklonjenih djela' : 'Nema djela za odabrane filtere'} />
      ) : (
        <div className="ac-table-wrap">
          <table className="ac-table">
            <thead>
              <tr>
                <th>Naslov</th><th>Umjetnik</th><th>Vidljivost</th>
                {deleted ? <><th>Uklonjeno</th><th>Obrazloženje</th></> : <th>Radnje</th>}
              </tr>
            </thead>
            <tbody>
              {items.map((a) => (
                <tr key={a.id}>
                  <td>{a.title}<small>{a.year_created ?? ''}</small></td>
                  <td>{a.artist_name}</td>
                  <td><span className={`ac-badge ${a.is_public ? 'ac-badge--ok' : 'ac-badge--neutral'}`}>{a.is_public ? 'Javno' : 'Privatno'}</span></td>
                  {deleted
                    ? <><td>{fmt(a.deleted_at)}</td><td>{a.deletion_reason || '—'}</td></>
                    : <td><button className="ac-btn ac-btn--small ac-btn--danger" onClick={() => setTarget(a)}>Ukloni</button></td>}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {target && (
        <RemoveDialog
          title="Ukloni djelo"
          what={`Uklanjaš djelo: ${target.title} (${target.artist_name})`}
          onClose={() => setTarget(null)}
          onConfirm={async (reason) => { await adminApi.artworks.remove(target.id, reason); setTarget(null); await load() }}
        />
      )}
    </>
  )
}
