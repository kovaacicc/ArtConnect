import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { adminApi, errMsg } from '../../services/adminApi'
import type { MonthlyReport } from '../../types/admin'
import { ErrorBox, Loading } from '../../components/artist/ui'

export default function AdminHome() {
  const [pending, setPending] = useState<number | null>(null)
  const [report, setReport] = useState<MonthlyReport | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([adminApi.users.list({ approved: 'false' }), adminApi.reports.monthly()])
      .then(([p, r]) => { setPending(p.length); setReport(r) })
      .catch((e) => setError(errMsg(e)))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <Loading />

  return (
    <div className="ac-dashboard">
      <header className="ac-hero">
        <h1>Administracija</h1>
        <div className="ac-admin-links">
          <Link to="/administrator/korisnici" className="ac-btn ac-btn--primary">Korisnici</Link>
          <Link to="/administrator/prilike" className="ac-btn ac-btn--ghost">Prilike</Link>
          <Link to="/administrator/djela" className="ac-btn ac-btn--ghost">Djela</Link>
        </div>
      </header>

      {error && <ErrorBox message={error} />}

      {pending !== null && pending > 0 && (
        <div className="ac-alert" role="status">
          <strong>Organizatori čekaju odobrenje: {pending}.</strong>{' '}
          <Link to="/administrator/korisnici?approved=false">Pregledaj zahtjeve</Link>
        </div>
      )}

      {report && (
        <>
          <h2 style={{ margin: 0 }}>Ovaj mjesec ({report.month}. {report.year}.)</h2>
          <div className="ac-stats-grid">
            <div className="ac-stat-card"><b>{report.registered_artists}</b><span>registriranih umjetnika</span></div>
            <div className="ac-stat-card"><b>{report.published_opportunities}</b><span>objavljenih prilika</span></div>
            <div className="ac-stat-card"><b>{report.submitted_applications}</b><span>predanih prijava</span></div>
          </div>
          <Link to="/administrator/izvjesca" className="ac-link">Izvješća za druge mjesece →</Link>
        </>
      )}
    </div>
  )
}
