import { useEffect, useState } from 'react'
import { adminApi, errMsg } from '../../services/adminApi'
import type { MonthlyReport } from '../../types/admin'
import { ErrorBox, Loading } from '../../components/artist/ui'

const MONTHS = ['Siječanj', 'Veljača', 'Ožujak', 'Travanj', 'Svibanj', 'Lipanj', 'Srpanj', 'Kolovoz', 'Rujan', 'Listopad', 'Studeni', 'Prosinac']

export default function AdminReports() {
  const now = new Date()
  const [year, setYear] = useState(now.getFullYear())
  const [month, setMonth] = useState(now.getMonth() + 1)
  const [report, setReport] = useState<MonthlyReport | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!year || year < 2000 || year > 2100) return
    setLoading(true)
    adminApi.reports.monthly(year, month)
      .then((r) => { setReport(r); setError('') })
      .catch((e) => { setReport(null); setError(errMsg(e)) })
      .finally(() => setLoading(false))
  }, [year, month])

  return (
    <>
      <header className="ac-page-head">
        <h1>Mjesečno izvješće</h1>
        <p className="ac-muted">Korištenje platforme po mjesecima. Mjeseci se računaju po UTC vremenu, pa se na rubu mjeseca može razlikovati 1 do 2 sata.</p>
      </header>

      <div className="ac-month-picker">
        <select className="ac-input" value={month} onChange={(e) => setMonth(Number(e.target.value))} aria-label="Mjesec">
          {MONTHS.map((m, i) => <option key={m} value={i + 1}>{m}</option>)}
        </select>
        <input className="ac-input ac-input--year" type="number" min={2000} max={2100} value={year} onChange={(e) => setYear(Number(e.target.value))} aria-label="Godina" />
      </div>

      {error && <ErrorBox message={error} />}
      {loading ? <Loading /> : report && (
        <div className="ac-stats-grid">
          <div className="ac-stat-card"><b>{report.registered_artists}</b><span>registriranih umjetnika</span></div>
          <div className="ac-stat-card"><b>{report.published_opportunities}</b><span>objavljenih prilika</span></div>
          <div className="ac-stat-card"><b>{report.submitted_applications}</b><span>predanih prijava</span></div>
        </div>
      )}
    </>
  )
}
