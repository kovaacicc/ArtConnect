import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import DecisionDialog, { type Decision } from '../../components/organizer/DecisionDialog'
import { formatDateTime } from '../../components/opportunities/format'
import StatusBadge from '../../components/opportunities/status'
import { errMsg } from '../../services/artistApi'
import { applicationsApi, PREGLED_PRIJAVA_SPREMAN } from '../../services/applicationsApi'
import { NotImplemented } from '../../components/artist/ui'
import { opportunitiesApi } from '../../services/opportunitiesApi'
import {
  APPLICATION_STATUS_LABELS, OPEN_STATUSES,
  type ApplicationArtwork, type OrganizerApplication,
} from '../../types/application'
import type { Opportunity } from '../../types/opportunity'
import '../../styles/applications.css'

type Filter = 'all' | 'open' | 'needs_info' | 'accepted' | 'rejected'

const FILTERS: { key: Filter; label: string; match: (a: OrganizerApplication) => boolean }[] = [
  { key: 'all', label: 'Sve', match: () => true },
  { key: 'open', label: 'Čekaju odluku', match: (a) => a.status === 'submitted' || a.status === 'in_review' },
  { key: 'needs_info', label: 'Potrebna dopuna', match: (a) => a.status === 'needs_info' },
  { key: 'accepted', label: 'Prihvaćene', match: (a) => a.status === 'accepted' },
  { key: 'rejected', label: 'Odbijene', match: (a) => a.status === 'rejected' },
]

// F-014, F-015 (UC-10, UC-11): organizator pregledava prijave na svoju priliku i odlučuje o njima.
export default function OpportunityApplications() {
  const id = Number(useParams().id)
  if (!PREGLED_PRIJAVA_SPREMAN) {
    return (
      <>
        <Link to={`/organizator/prilike/${id}`} className="ac-back">← Natrag na priliku</Link>
        <NotImplemented what="Pregled prijava bit će dostupan kad backend dobije rute za pregled prijava i odluke." />
      </>
    )
  }
  return <ApplicationsReview id={id} />
}

function ApplicationsReview({ id }: { id: number }) {
  const [opportunity, setOpportunity] = useState<Opportunity | null>(null)
  const [items, setItems] = useState<OrganizerApplication[] | null>(null)
  const [error, setError] = useState('')
  const [filter, setFilter] = useState<Filter>('all')
  const [openId, setOpenId] = useState<number | null>(null)
  const [action, setAction] = useState<{ app: OrganizerApplication; decision: Decision } | null>(null)
  const [notice, setNotice] = useState('')

  useEffect(() => {
    opportunitiesApi.get(id).then(setOpportunity).catch((e) => setError(errMsg(e)))
    applicationsApi.forOpportunity(id).then(setItems).catch((e) => setError(errMsg(e)))
  }, [id])

  const done = (updated: OrganizerApplication) => {
    setItems((list) => list?.map((a) => (a.id === updated.id ? updated : a)) ?? null)
    setNotice(`Prijava umjetnika ${updated.artist.name}: ${APPLICATION_STATUS_LABELS[updated.status].toLowerCase()}.`)
    setAction(null)
  }

  const current = FILTERS.find((f) => f.key === filter)!
  const shown = items?.filter(current.match) ?? []

  return (
    <>
      <Link to={`/organizator/prilike/${id}`} className="ac-back">← Natrag na priliku</Link>

      <header className="ac-page-head">
        {opportunity && <div className="org-card-top"><StatusBadge status={opportunity.status} /></div>}
        <h1>Prijave{opportunity ? `: ${opportunity.title}` : ''}</h1>
        <p className="ac-muted">Pregledajte prijave umjetnika te ih prihvatite, odbijte ili zatražite dopunu.</p>
      </header>

      {notice && <p className="ac-note ac-note--good" role="status">{notice}</p>}
      {error && <p className="ac-note ac-note--bad" role="alert">{error}</p>}
      {!items && !error && <p className="ac-muted" role="status">Učitavanje…</p>}

      {items && (
        <div className="ac-tabs" role="tablist" aria-label="Filtar prijava">
          {FILTERS.map((f) => (
            <button key={f.key} role="tab" aria-selected={filter === f.key}
              className={filter === f.key ? 'is-active' : ''} onClick={() => setFilter(f.key)}>
              {f.label} ({items.filter(f.match).length})
            </button>
          ))}
        </div>
      )}

      {items?.length === 0 && (
        <div className="ac-empty">
          <h3>Još nema prijava</h3>
          <p className="ac-muted">
            {opportunity?.status === 'preparation'
              ? 'Prilika je u pripremi. Umjetnici se mogu prijaviti tek kad je objavite.'
              : 'Kad se umjetnici prijave, njihove prijave pojavit će se ovdje.'}
          </p>
        </div>
      )}

      {items && items.length > 0 && shown.length === 0 && (
        <p className="ac-muted">Nema prijava u ovoj skupini.</p>
      )}

      <div className="app-list">
        {shown.map((a) => (
          <ApplicationCard
            key={a.id}
            application={a}
            open={openId === a.id}
            canDecide={!!opportunity && DECISION_OPPORTUNITY_STATUSES.includes(opportunity.status)}
            onToggle={() => setOpenId(openId === a.id ? null : a.id)}
            onDecide={(decision) => { setNotice(''); setAction({ app: a, decision }) }}
          />
        ))}
      </div>

      {action && (
        <DecisionDialog
          application={action.app}
          decision={action.decision}
          onClose={() => setAction(null)}
          onDone={done}
        />
      )}
    </>
  )
}

// Organizator odlučuje dok je prilika otvorena, zatvorena za prijave ili u odabiru (F-014)
const DECISION_OPPORTUNITY_STATUSES: Opportunity['status'][] = ['open', 'closed', 'selection']

function ApplicationCard({ application: a, open, canDecide, onToggle, onDecide }: {
  application: OrganizerApplication
  open: boolean
  canDecide: boolean
  onToggle: () => void
  onDecide: (d: Decision) => void
}) {
  const undecided = canDecide && OPEN_STATUSES.includes(a.status)

  return (
    <article className="ac-card ac-card--collapsible">
      <button type="button" className="ac-card__header-click app-head" onClick={onToggle} aria-expanded={open}>
        <span className="app-head__main">
          <h3>{a.artist.name}</h3>
          <span className="ac-muted ac-small">Predano {formatDateTime(a.submitted_at)}</span>
        </span>
        <span className={`ac-badge app-badge--${a.status}`}>{APPLICATION_STATUS_LABELS[a.status]}</span>
      </button>

      {open && (
        <div className="ac-card__details">
          {a.status === 'needs_info' && a.info_request && (
            <div className="ac-note ac-note--warn">
              <strong>Tražena dopuna</strong>
              <p className="ac-small app-pre">{a.info_request}</p>
            </div>
          )}
          {a.status === 'rejected' && (
            <div className="ac-note ac-note--bad">
              <strong>Razlog odbijanja</strong>
              <p className="ac-small app-pre">{a.rejection_reason || 'Razlog nije upisan.'}</p>
            </div>
          )}

          <section>
            <h4>Poruka umjetnika</h4>
            <p className="app-pre">{a.message || <span className="ac-muted">Umjetnik nije napisao poruku.</span>}</p>
          </section>

          <section>
            <h4>Odabrana djela ({a.artworks.length})</h4>
            {a.artworks.length === 0
              ? <p className="ac-muted">Nema odabranih djela.</p>
              : <div className="app-artworks">{a.artworks.map((w) => <ArtworkTile key={w.id} artwork={w} />)}</div>}
          </section>

          <section>
            <h4>Dodatni materijali ({a.materials.length})</h4>
            {a.materials.length === 0 ? <p className="ac-muted">Nema priloženih materijala.</p> : (
              <ul className="app-materials">
                {a.materials.map((m, i) => (
                  <li key={m.id ?? i}><a href={m.url} target="_blank" rel="noreferrer">{m.name || m.url} ↗</a></li>
                ))}
              </ul>
            )}
          </section>

          {undecided && (
            <div className="ac-row ac-row--end">
              {a.status !== 'needs_info' && (
                <button type="button" className="ac-btn ac-btn--ghost" onClick={() => onDecide('request_info')}>Zatraži dopunu</button>
              )}
              <button type="button" className="ac-btn ac-btn--danger" onClick={() => onDecide('reject')}>Odbij</button>
              <button type="button" className="ac-btn ac-btn--primary" onClick={() => onDecide('accept')}>Prihvati</button>
            </div>
          )}
        </div>
      )}
    </article>
  )
}

const isImage = (f: { url: string; file_type: string }) =>
  f.file_type.startsWith('image') || /\.(jpe?g|png|gif|webp|avif)(\?|$)/i.test(f.url)

function ArtworkTile({ artwork: w }: { artwork: ApplicationArtwork }) {
  const files = w.files ?? []
  const image = files.find(isImage)
  const details = [w.year_created, w.technique].filter(Boolean).join(' · ')
  return (
    <figure className="app-artwork">
      {image
        ? <a href={image.url} target="_blank" rel="noreferrer"><img src={image.url} alt={w.title} loading="lazy" /></a>
        : <div className="app-artwork__placeholder" aria-hidden="true">Bez slike</div>}
      <figcaption>
        <strong>{w.title}</strong>
        {details && <span className="ac-muted ac-small">{details}</span>}
        {files.filter((f) => f !== image).map((f) => (
          <a key={f.id} className="ac-small" href={f.url} target="_blank" rel="noreferrer">Datoteka ↗</a>
        ))}
      </figcaption>
    </figure>
  )
}
