import { useCallback, useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { adminApi, errMsg } from '../../services/adminApi'
import { adminName, type AdminUser } from '../../types/admin'
import { Empty, ErrorBox, Loading, Modal } from '../../components/artist/ui'

const ROLE_LABEL: Record<string, string> = { artist: 'Umjetnik', organizer: 'Organizator', admin: 'Administrator' }

export default function AdminUsers() {
  const [params] = useSearchParams()
  const [q, setQ] = useState('')
  const [role, setRole] = useState('')
  const [active, setActive] = useState('')
  const [approved, setApproved] = useState(params.get('approved') ?? '')
  const [users, setUsers] = useState<AdminUser[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [editId, setEditId] = useState<number | null>(null)
  const [toDelete, setToDelete] = useState<AdminUser | null>(null)

  const load = useCallback(() => {
    setLoading(true)
    return adminApi.users
      .list({ role, is_active: active, approved, search: q.trim() })
      .then((u) => { setUsers(u); setError('') })
      .catch((e) => setError(errMsg(e)))
      .finally(() => setLoading(false))
  }, [q, role, active, approved])

  // Kratka odgoda da se ne šalje zahtjev na svako slovo pretrage.
  useEffect(() => {
    const t = setTimeout(load, 300)
    return () => clearTimeout(t)
  }, [load])

  const run = async (fn: () => Promise<unknown>) => {
    try { setError(''); await fn(); await load() } catch (e) { setError(errMsg(e)) }
  }

  // Greška brisanja prikazuje se u dijalogu, ne iza njega na stranici.
  const [deleting, setDeleting] = useState(false)
  const [deleteError, setDeleteError] = useState('')
  const closeDelete = () => { setToDelete(null); setDeleteError('') }
  const confirmDelete = async () => {
    if (!toDelete) return
    setDeleting(true)
    setDeleteError('')
    try { await adminApi.users.remove(toDelete.id); closeDelete(); await load() }
    catch (e) { setDeleteError(errMsg(e)) }
    finally { setDeleting(false) }
  }

  return (
    <>
      <header className="ac-page-head">
        <h1>Korisnici</h1>
        <p className="ac-muted">Umjetnici i organizatori. Administratori se ne prikazuju.</p>
      </header>

      <form className="ac-filters" onSubmit={(e) => e.preventDefault()} role="search">
        <input className="ac-input ac-input--grow" type="search" placeholder="Pretraži po e-pošti, imenu ili nazivu" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Pretraga" />
        <select className="ac-input" value={role} onChange={(e) => setRole(e.target.value)} aria-label="Uloga">
          <option value="">Sve uloge</option>
          <option value="artist">Umjetnici</option>
          <option value="organizer">Organizatori</option>
        </select>
        <select className="ac-input" value={active} onChange={(e) => setActive(e.target.value)} aria-label="Status računa">
          <option value="">Svi računi</option>
          <option value="true">Aktivni</option>
          <option value="false">Blokirani</option>
        </select>
        <select className="ac-input" value={approved} onChange={(e) => setApproved(e.target.value)} aria-label="Odobrenje organizatora">
          <option value="">Odobrenje: svi</option>
          <option value="false">Čekaju odobrenje</option>
          <option value="true">Odobreni organizatori</option>
        </select>
      </form>

      {error && <ErrorBox message={error} />}

      {loading ? <Loading /> : users.length === 0 ? (
        <Empty title="Nema korisnika za odabrane filtere" />
      ) : (
        <div className="ac-table-wrap">
          <table className="ac-table">
            <thead>
              <tr><th>Ime / naziv</th><th>Uloga</th><th>Status</th><th>Registriran</th><th>Radnje</th></tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id}>
                  <td>{adminName(u)}<small>{u.email}</small></td>
                  <td>{ROLE_LABEL[u.role] ?? u.role}</td>
                  <td>
                    <div className="ac-badges">
                      <span className={`ac-badge ${u.is_active ? 'ac-badge--ok' : 'ac-badge--bad'}`}>{u.is_active ? 'Aktivan' : 'Blokiran'}</span>
                      {u.organizer_profile && (
                        <span className={`ac-badge ${u.organizer_profile.approved ? 'ac-badge--ok' : 'ac-badge--warn'}`}>
                          {u.organizer_profile.approved ? 'Odobren' : 'Čeka odobrenje'}
                        </span>
                      )}
                    </div>
                  </td>
                  <td>{u.registered_at ? new Date(u.registered_at).toLocaleDateString('hr-HR') : '—'}</td>
                  <td>
                    <div className="ac-actions">
                      <button className="ac-btn ac-btn--small ac-btn--ghost" onClick={() => setEditId(u.id)}>Uredi</button>
                      {u.organizer_profile && (u.organizer_profile.approved
                        ? <button className="ac-btn ac-btn--small ac-btn--ghost" onClick={() => run(() => adminApi.users.revokeApproval(u.id))}>Povuci odobrenje</button>
                        : <button className="ac-btn ac-btn--small" onClick={() => run(() => adminApi.users.approve(u.id))}>Odobri</button>)}
                      {u.is_active
                        ? <button className="ac-btn ac-btn--small ac-btn--ghost" onClick={() => run(() => adminApi.users.block(u.id))}>Blokiraj</button>
                        : <button className="ac-btn ac-btn--small" onClick={() => run(() => adminApi.users.unblock(u.id))}>Odblokiraj</button>}
                      <button className="ac-btn ac-btn--small ac-btn--danger" onClick={() => setToDelete(u)}>Obriši</button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {editId !== null && (
        <EditModal id={editId} onClose={() => setEditId(null)} onSaved={() => { setEditId(null); load() }} />
      )}

      {toDelete && (
        <Modal title="Trajno brisanje korisnika" onClose={closeDelete}>
          <div className="ac-form">
            <div className="ac-note ac-note--bad">
              <strong>Brišeš: {adminName(toDelete)}</strong>
              <p className="ac-small">
                {toDelete.role === 'artist'
                  ? 'Brisanje je trajno i briše cijeli portfolio i sve prijave tog umjetnika.'
                  : 'Brisanje je trajno i briše sve prilike tog organizatora te tuđe prijave na njih.'}
              </p>
              <p className="ac-small">Za blaže slučajeve umjesto brisanja koristi blokiranje.</p>
            </div>
            {deleteError && <ErrorBox message={deleteError} />}
            <div className="ac-row ac-row--end">
              <button className="ac-btn ac-btn--ghost" onClick={closeDelete}>Odustani</button>
              <button className="ac-btn ac-btn--danger" disabled={deleting} onClick={confirmDelete}>
                {deleting ? 'Brišem…' : 'Trajno obriši'}
              </button>
            </div>
          </div>
        </Modal>
      )}
    </>
  )
}

function EditModal({ id, onClose, onSaved }: { id: number; onClose: () => void; onSaved: () => void }) {
  const [u, setU] = useState<AdminUser | null>(null)
  const [f, setF] = useState<Record<string, string>>({})
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    adminApi.users.get(id).then((x) => {
      setU(x)
      setF({
        display_name: x.display_name ?? '',
        first_name: x.artist_profile?.first_name ?? '',
        last_name: x.artist_profile?.last_name ?? '',
        biography: x.artist_profile?.biography ?? '',
        work_description: x.artist_profile?.work_description ?? '',
        website_url: x.artist_profile?.website_url ?? '',
        social_url: x.artist_profile?.social_url ?? '',
        name: x.organizer_profile?.name ?? '',
        organization_type: x.organizer_profile?.organization_type ?? '',
        description: x.organizer_profile?.description ?? '',
      })
    }).catch((e) => setError(errMsg(e)))
  }, [id])

  const set = (k: string, v: string) => setF((x) => ({ ...x, [k]: v }))
  const field = (k: string, label: string, area = false) => (
    <label>{label}
      {area
        ? <textarea className="ac-input" rows={3} value={f[k] ?? ''} onChange={(e) => set(k, e.target.value)} />
        : <input className="ac-input" value={f[k] ?? ''} onChange={(e) => set(k, e.target.value)} />}
    </label>
  )

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!u) return
    setBusy(true)
    setError('')
    const body: Record<string, unknown> = { display_name: f.display_name }
    if (u.artist_profile) {
      body.artist_profile = {
        first_name: f.first_name, last_name: f.last_name, biography: f.biography,
        work_description: f.work_description, website_url: f.website_url, social_url: f.social_url,
      }
    }
    if (u.organizer_profile) {
      body.organizer_profile = { name: f.name, organization_type: f.organization_type, description: f.description }
    }
    try { await adminApi.users.update(id, body); onSaved() } catch (err) { setError(errMsg(err)); setBusy(false) }
  }

  return (
    <Modal title="Uredi korisnika" onClose={onClose}>
      {!u ? (error ? <ErrorBox message={error} /> : <Loading />) : (
        <form className="ac-form" onSubmit={submit}>
          <p className="ac-muted ac-small">{u.email}</p>
          {field('display_name', 'Prikazno ime')}
          {u.artist_profile && (
            <>
              <div className="ac-row">
                <div className="ac-grow">{field('first_name', 'Ime')}</div>
                <div className="ac-grow">{field('last_name', 'Prezime')}</div>
              </div>
              {field('biography', 'Biografija', true)}
              {field('work_description', 'Opis rada', true)}
              {field('website_url', 'Web-stranica')}
              {field('social_url', 'Društvena mreža')}
            </>
          )}
          {u.organizer_profile && (
            <>
              {field('name', 'Naziv organizatora')}
              {field('organization_type', 'Vrsta organizacije')}
              {field('description', 'Opis', true)}
            </>
          )}
          {error && <ErrorBox message={error} />}
          <div className="ac-row ac-row--end">
            <button type="button" className="ac-btn ac-btn--ghost" onClick={onClose}>Odustani</button>
            <button className="ac-btn ac-btn--primary" disabled={busy}>{busy ? 'Spremam…' : 'Spremi'}</button>
          </div>
        </form>
      )}
    </Modal>
  )
}
