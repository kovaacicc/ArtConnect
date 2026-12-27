import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ApplicationBadge,
  Empty,
  ErrorBox,
  Loading,
} from "../../components/artist/ui";
import { artistApi, errMsg, formatDate } from "../../services/artistApi";
import {
  APPLICATION_STATUS_LABEL,
  type Application,
  type ApplicationStatus,
} from "../../types/artist";
import "../../styles/applications.css";

type Filter = ApplicationStatus | "all";

const STATUSES = Object.keys(APPLICATION_STATUS_LABEL) as ApplicationStatus[];

export default function Applications() {
  const [apps, setApps] = useState<Application[] | null>(null);
  const [error, setError] = useState("");
  const [filter, setFilter] = useState<Filter>("all");

  useEffect(() => {
    artistApi
      .getMyApplications()
      .then(setApps)
      .catch((e) => setError(errMsg(e)));
  }, []);

  return (
    <>
      <header className="ac-page-head">
        <h1>Moje prijave</h1>
        <p className="ac-muted">Prati status svake svoje prijave.</p>
      </header>

      {error ? (
        <ErrorBox message={error} />
      ) : apps === null ? (
        <Loading />
      ) : apps.length === 0 ? (
        <Empty
          title="Još nemaš nijednu prijavu"
          text="Kad se prijaviš na priliku, ovdje ćeš vidjeti njezin status."
          action={
            <Link className="ac-btn ac-btn--primary" to="/umjetnik/prilike">
              Pronađi prilike
            </Link>
          }
        />
      ) : (
        <>
          <StatusTabs apps={apps} filter={filter} onChange={setFilter} />
          <div className="app-list">
            {apps
              .filter((app) => filter === "all" || app.status === filter)
              .map((app) => (
                <ApplicationCard key={app.id} app={app} />
              ))}
          </div>
        </>
      )}
    </>
  );
}

function StatusTabs({
  apps,
  filter,
  onChange,
}: {
  apps: Application[];
  filter: Filter;
  onChange: (filter: Filter) => void;
}) {
  const count = (status: ApplicationStatus) =>
    apps.filter((app) => app.status === status).length;
  const options: { value: Filter; label: string }[] = [
    { value: "all", label: `Sve (${apps.length})` },
    ...STATUSES.filter((s) => count(s) > 0).map((s) => ({
      value: s,
      label: `${APPLICATION_STATUS_LABEL[s]} (${count(s)})`,
    })),
  ];

  return (
    <div
      className="ac-tabs"
      role="group"
      aria-label="Filtriraj prijave po statusu"
    >
      {options.map((o) => (
        <button
          key={o.value}
          type="button"
          className={filter === o.value ? "is-active" : ""}
          aria-pressed={filter === o.value}
          onClick={() => onChange(o.value)}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}

function ApplicationCard({ app }: { app: Application }) {
  const [open, setOpen] = useState(false);
  const detailsId = `prijava-${app.id}`;

  return (
    <article className="ac-card ac-card--collapsible">
      <button
        type="button"
        className="ac-card__header-click app-head"
        aria-expanded={open}
        aria-controls={detailsId}
        onClick={() => setOpen(!open)}
      >
        <span className="app-head__main">
          <strong>{app.opportunity_title}</strong>
          <span className="ac-muted ac-small">
            Predano {formatDate(app.submitted_at)}
          </span>
        </span>
        <ApplicationBadge status={app.status} />
      </button>

      {app.status === "rejected" && app.rejection_reason && (
        <div className="ac-note ac-note--bad app-note">
          <strong>Razlog odbijanja</strong>
          <p className="app-pre">{app.rejection_reason}</p>
        </div>
      )}

      {open && (
        <div className="ac-card__details" id={detailsId}>
          {app.message && (
            <section>
              <h4>Tvoja poruka</h4>
              <p className="app-pre">{app.message}</p>
            </section>
          )}
          <section>
            <h4>Priložena djela</h4>
            {app.artworks.length === 0 ? (
              <p className="ac-muted">Nema priloženih djela.</p>
            ) : (
              <div className="ac-row">
                {app.artworks.map((artwork) => (
                  <span key={artwork.id} className="ac-chip">
                    {artwork.title}
                  </span>
                ))}
              </div>
            )}
          </section>
          {app.materials.length > 0 && (
            <section>
              <h4>Dodatni materijali</h4>
              <ul className="app-materials">
                {app.materials.map((m, i) => (
                  <li key={i}>
                    <a href={m.url} target="_blank" rel="noopener noreferrer">
                      {m.name}
                    </a>
                  </li>
                ))}
              </ul>
            </section>
          )}

          {app.opportunity_status !== "preparation" && (
            <div>
              <Link
                className="ac-btn ac-btn--small"
                to={`/umjetnik/prilike/${app.opportunity_id}`}
              >
                Otvori priliku
              </Link>
            </div>
          )}
        </div>
      )}
    </article>
  );
}
