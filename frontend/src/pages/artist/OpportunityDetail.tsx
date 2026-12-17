import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { opportunitiesApi } from "../../services/opportunitiesApi";
import { artistApi, formatDate } from "../../services/artistApi";
import type { ApplicationStatus, Opportunity } from "../../types/artist";
import {
  ApplicationBadge,
  Empty,
  Loading,
  OpportunityBadge,
} from "../../components/artist/ui";
import ApplyForm from "../../components/artist/ApplyForm";

function isOpenForApplications(opp: Opportunity) {
  if (opp.status !== "open") return false;
  if (!opp.deadline) return true;
  const today = new Date().toLocaleDateString("sv-SE");
  return opp.deadline >= today;
}

export default function OpportunityDetail() {
  const { id = "" } = useParams();
  const [opp, setOpp] = useState<Opportunity | null | undefined>(undefined);
  const [myStatus, setMyStatus] = useState<
    ApplicationStatus | null | undefined
  >(undefined);
  const [formOpen, setFormOpen] = useState(false);
  const [justApplied, setJustApplied] = useState(false);

  useEffect(() => {
    const numericId = Number(id);
    if (isNaN(numericId)) {
      setOpp(null);
      return;
    }
    opportunitiesApi
      .get(numericId)
      .then(setOpp)
      .catch(() => setOpp(null));
    artistApi
      .getMyApplications()
      .then((apps) =>
        setMyStatus(
          apps.find((a) => a.opportunity_id === numericId)?.status ?? null,
        ),
      )
      .catch(() => setMyStatus(null));
  }, [id]);

  if (opp === undefined) return <Loading />;
  if (opp === null)
    return (
      <Empty
        title="Prilika nije pronađena"
        action={
          <Link className="ac-btn" to="/umjetnik/prilike">
            Natrag na prilike
          </Link>
        }
      />
    );

  return (
    <>
      <Link to="/umjetnik/prilike" className="ac-back">
        ← Sve prilike
      </Link>
      <header className="ac-page-head">
        <div className="ac-row">
          <span className="ac-chip">{opp.field_name}</span>
          <OpportunityBadge status={opp.status} />
        </div>
        <h1>{opp.title}</h1>
        <p className="ac-muted">{opp.organizer_name}</p>
      </header>

      <div className="ac-cols--detail">
        <section>
          <p className="ac-prose">{opp.description}</p>
          <dl className="ac-meta ac-meta--stack">
            <div>
              <dt>Rok za prijavu</dt>
              <dd>{opp.deadline ? formatDate(opp.deadline) : "Nema roka"}</dd>
            </div>
            <div>
              <dt>Događanje</dt>
              <dd>
                {opp.starts_at ? formatDate(opp.starts_at) : "Nije definirano"}
              </dd>
            </div>
            <div>
              <dt>Mjesto</dt>
              <dd>{opp.address || "Nije navedeno"}</dd>
            </div>
            {opp.age_criteria && (
              <div>
                <dt>Dob</dt>
                <dd>{opp.age_criteria}</dd>
              </div>
            )}
            {opp.reward && (
              <div>
                <dt>Nagrada / naknada</dt>
                <dd>{opp.reward}</dd>
              </div>
            )}
          </dl>

          <h3 style={{ marginBottom: "0.75rem" }}>Prijava na priliku</h3>

          {myStatus === undefined ? (
            <Loading />
          ) : myStatus ? (
            <div className={`ac-note ${justApplied ? "ac-note--good" : ""}`}>
              <strong>
                {justApplied
                  ? "Prijava je poslana!"
                  : "Već ste se prijavili na ovu priliku."}
              </strong>
              <div className="ac-row">
                <span className="ac-muted">Status:</span>
                <ApplicationBadge status={myStatus} />
              </div>
              <Link className="ac-btn ac-btn--small" to="/umjetnik/prijave">
                Moje prijave
              </Link>
            </div>
          ) : !isOpenForApplications(opp) ? (
            <div className="ac-note ac-note--warn">
              <strong>Prijave za ovu priliku nisu otvorene.</strong>
            </div>
          ) : formOpen ? (
            <ApplyForm
              opportunityId={opp.id}
              onApplied={(app) => {
                setMyStatus(app.status);
                setJustApplied(true);
                setFormOpen(false);
              }}
              onCancel={() => setFormOpen(false)}
            />
          ) : (
            <button
              className="ac-btn ac-btn--primary"
              onClick={() => setFormOpen(true)}
            >
              Prijavi se
            </button>
          )}
        </section>

        {opp.address && (
          <section>
            <iframe
              className="ac-map"
              title={`Karta: ${opp.address}`}
              loading="lazy"
              src={`https://www.google.com/maps?q=${encodeURIComponent(opp.address)}&output=embed`}
            />
          </section>
        )}
      </div>
    </>
  );
}
