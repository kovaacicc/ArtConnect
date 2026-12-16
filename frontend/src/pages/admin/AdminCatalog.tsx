import { useEffect, useState } from 'react'
import { adminApi, errMsg } from '../../services/adminApi'
import type { NamedItem, SettingItem } from '../../types/admin'
import { ErrorBox, Loading } from '../../components/artist/ui'

type Tab = 'fields' | 'criteria' | 'settings'

export default function AdminCatalog() {
  const [tab, setTab] = useState<Tab>('fields')
  return (
    <>
      <header className="ac-page-head">
        <h1>Postavke sustava</h1>
        <p className="ac-muted">Područja umjetnosti, kriteriji pretraživanja i osnovne postavke.</p>
      </header>

      <div className="ac-tabs" role="tablist">
        {([['fields', 'Područja umjetnosti'], ['criteria', 'Kriteriji pretraživanja'], ['settings', 'Postavke']] as [Tab, string][]).map(([k, l]) => (
          <button key={k} role="tab" aria-selected={tab === k} className={tab === k ? 'is-active' : ''} onClick={() => setTab(k)}>{l}</button>
        ))}
      </div>

      {tab === 'fields' && (
        <NamedList
          label="Novo područje"
          note="Područja se ne brišu, nego deaktiviraju. Neaktivno područje se više ne može odabrati, a postojeći podaci ostaju."
          load={adminApi.artFields.list} create={adminApi.artFields.create} update={adminApi.artFields.update}
        />
      )}
      {tab === 'criteria' && (
        <NamedList
          label="Novi kriterij"
          note="Kriteriji se zasad ne koriste drugdje u aplikaciji."
          load={adminApi.criteria.list} create={adminApi.criteria.create} update={adminApi.criteria.update} remove={adminApi.criteria.remove}
        />
      )}
      {tab === 'settings' && <Settings />}
    </>
  )
}

function NamedList({ label, note, load, create, update, remove }: {
  label: string
  note: string
  load: () => Promise<NamedItem[]>
  create: (name: string) => Promise<unknown>
  update: (id: number, patch: { name?: string; active?: boolean }) => Promise<unknown>
  remove?: (id: number) => Promise<unknown>
}) {
  const [items, setItems] = useState<NamedItem[]>([])
  const [drafts, setDrafts] = useState<Record<number, string>>({})
  const [name, setName] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  const reload = () => load().then((r) => { setItems(r); setDrafts({}) }).catch((e) => setError(errMsg(e))).finally(() => setLoading(false))
  useEffect(() => { reload() }, []) // eslint-disable-line react-hooks/exhaustive-deps

  const run = async (fn: () => Promise<unknown>) => {
    try { setError(''); await fn(); await reload() } catch (e) { setError(errMsg(e)) }
  }

  return (
    <>
      <p className="ac-muted ac-small" style={{ marginBottom: '1rem' }}>{note}</p>
      <form className="ac-inline-form" onSubmit={(e) => { e.preventDefault(); if (name.trim()) run(async () => { await create(name.trim()); setName('') }) }}>
        <input className="ac-input" placeholder={label} aria-label={label} value={name} onChange={(e) => setName(e.target.value)} />
        <button className="ac-btn ac-btn--primary" disabled={!name.trim()}>Dodaj</button>
      </form>

      {error && <ErrorBox message={error} />}
      {loading ? <Loading /> : (
        <div className="ac-table-wrap">
          <table className="ac-table">
            <thead><tr><th>Naziv</th><th>Status</th><th>Radnje</th></tr></thead>
            <tbody>
              {items.map((it) => {
                const draft = drafts[it.id]
                const changed = draft !== undefined && draft.trim() !== '' && draft !== it.name
                return (
                  <tr key={it.id}>
                    <td>
                      <input className="ac-input" value={draft ?? it.name} aria-label={`Naziv: ${it.name}`}
                        onChange={(e) => setDrafts({ ...drafts, [it.id]: e.target.value })} />
                    </td>
                    <td><span className={`ac-badge ${it.active ? 'ac-badge--ok' : 'ac-badge--neutral'}`}>{it.active ? 'Aktivno' : 'Neaktivno'}</span></td>
                    <td>
                      <div className="ac-actions">
                        {changed && <button className="ac-btn ac-btn--small ac-btn--primary" onClick={() => run(() => update(it.id, { name: draft.trim() }))}>Spremi naziv</button>}
                        <button className="ac-btn ac-btn--small ac-btn--ghost" onClick={() => run(() => update(it.id, { active: !it.active }))}>
                          {it.active ? 'Deaktiviraj' : 'Aktiviraj'}
                        </button>
                        {remove && (
                          <button className="ac-btn ac-btn--small ac-btn--danger"
                            onClick={() => window.confirm(`Obrisati „${it.name}”?`) && run(() => remove(it.id))}>Obriši</button>
                        )}
                      </div>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </>
  )
}

function Settings() {
  const [items, setItems] = useState<SettingItem[]>([])
  const [drafts, setDrafts] = useState<Record<string, string>>({})
  const [key, setKey] = useState('')
  const [value, setValue] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  const reload = () => adminApi.settings.list().then((r) => { setItems(r); setDrafts({}) }).catch((e) => setError(errMsg(e))).finally(() => setLoading(false))
  useEffect(() => { reload() }, [])

  const run = async (fn: () => Promise<unknown>) => {
    try { setError(''); await fn(); await reload() } catch (e) { setError(errMsg(e)) }
  }

  return (
    <>
      <p className="ac-muted ac-small" style={{ marginBottom: '1rem' }}>Ključ se ne može mijenjati, samo vrijednost. Postavke se zasad ne koriste drugdje u aplikaciji.</p>
      <form className="ac-inline-form" onSubmit={(e) => { e.preventDefault(); if (key.trim()) run(async () => { await adminApi.settings.create(key.trim(), value); setKey(''); setValue('') }) }}>
        <input className="ac-input" placeholder="Ključ" aria-label="Ključ" value={key} onChange={(e) => setKey(e.target.value)} />
        <input className="ac-input" placeholder="Vrijednost" aria-label="Vrijednost" value={value} onChange={(e) => setValue(e.target.value)} />
        <button className="ac-btn ac-btn--primary" disabled={!key.trim()}>Dodaj</button>
      </form>

      {error && <ErrorBox message={error} />}
      {loading ? <Loading /> : (
        <div className="ac-table-wrap">
          <table className="ac-table">
            <thead><tr><th>Ključ</th><th>Vrijednost</th><th>Radnje</th></tr></thead>
            <tbody>
              {items.map((s) => {
                const draft = drafts[s.setting_key]
                return (
                  <tr key={s.setting_key}>
                    <td>{s.setting_key}</td>
                    <td>
                      <input className="ac-input" value={draft ?? s.value} aria-label={`Vrijednost: ${s.setting_key}`}
                        onChange={(e) => setDrafts({ ...drafts, [s.setting_key]: e.target.value })} />
                    </td>
                    <td>
                      <div className="ac-actions">
                        {draft !== undefined && draft !== s.value && (
                          <button className="ac-btn ac-btn--small ac-btn--primary" onClick={() => run(() => adminApi.settings.update(s.setting_key, draft))}>Spremi</button>
                        )}
                        <button className="ac-btn ac-btn--small ac-btn--danger"
                          onClick={() => window.confirm(`Obrisati postavku „${s.setting_key}”?`) && run(() => adminApi.settings.remove(s.setting_key))}>Obriši</button>
                      </div>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </>
  )
}
