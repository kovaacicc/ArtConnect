import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { ApiError } from "../../services/api";
import { artistApi, errMsg } from "../../services/artistApi";
import type {
  ApplicationCreated,
  ApplicationMaterial,
  Artwork,
} from "../../types/artist";
import { ErrorBox, Loading } from "./ui";

const BACKEND_MESSAGES: Record<string, string> = {
  "This opportunity is not open for applications.":
    "Prilika trenutno nije otvorena za prijave.",
  "The application deadline has passed.": "Rok za prijavu je istekao.",
  "You have already applied to this opportunity.":
    "Već ste se prijavili na ovu priliku.",
  "Some artworks do not exist or are not public.":
    "Neka odabrana djela više ne postoje ili nisu javna. Osvježite stranicu.",
};

function translateError(e: unknown): string {
  if (e instanceof ApiError) {
    const parts = [e.message, ...Object.values(e.fieldErrors)].filter(Boolean);
    const known = parts.map((p) => BACKEND_MESSAGES[p.trim()]).filter(Boolean);
    if (known.length) return known.join(" ");
    if (e.fieldErrors.materials)
      return "Provjerite poveznice dodatnih materijala (moraju počinjati s https://).";
  }

  return errMsg(e);
}

interface Props {
  opportunityId: number;
  onApplied: (application: ApplicationCreated) => void;
  onCancel: () => void;
}

export default function ApplyForm({
  opportunityId,
  onApplied,
  onCancel,
}: Props) {
  const [artworks, setArtworks] = useState<Artwork[] | null>(null);
  const [selected, setSelected] = useState<number[]>([]);
  const [message, setMessage] = useState("");
  const [materials, setMaterials] = useState<ApplicationMaterial[]>([]);
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);

  useEffect(() => {
    artistApi
      .getArtworks()
      .then((all) => setArtworks(all.filter((a) => a.is_public)))
      .catch((e) => {
        setArtworks([]);
        setError(errMsg(e));
      });
  }, []);
  const toggleArtwork = (id: number) =>
    setSelected((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id],
    );

  const updateMaterial = (
    index: number,
    field: keyof ApplicationMaterial,
    value: string,
  ) =>
    setMaterials((prev) =>
      prev.map((m, i) => (i === index ? { ...m, [field]: value } : m)),
    );

  const removeMaterial = (index: number) =>
    setMaterials((prev) => prev.filter((_, i) => i !== index));
  async function submit(e: FormEvent) {
    e.preventDefault();
    setError("");

    if (selected.length === 0) {
      setError("Odaberite barem jedno djelo iz portfolija.");
      return;
    }

    const filled = materials
      .map((m) => ({ name: m.name.trim(), url: m.url.trim() }))
      .filter((m) => m.name || m.url);
    if (filled.some((m) => !m.name || !m.url)) {
      setError("Svaki dodatni materijal treba imati i naziv i poveznicu.");
      return;
    }

    setSending(true);
    try {
      const application = await artistApi.applyToOpportunity(opportunityId, {
        message: message.trim(),
        artwork_ids: selected,
        materials: filled,
      });
      onApplied(application);
    } catch (err) {
      setError(translateError(err));
    } finally {
      setSending(false);
    }
  }
  if (artworks === null) return <Loading />;

  if (artworks.length === 0 && !error) {
    return (
      <div className="ac-note ac-note--warn">
        <strong>Nemate javnih djela u portfoliju.</strong>
        <span>
          Za prijavu treba odabrati barem jedno javno djelo. Dodajte ga ili ga
          označite kao javno na profilu.
        </span>
        <Link className="ac-btn ac-btn--small" to="/umjetnik/profil">
          Na profil
        </Link>
      </div>
    );
  }
  return (
    <form className="ac-form ac-card" onSubmit={submit}>
      <fieldset style={{ border: 0, padding: 0, margin: 0 }}>
        <legend className="ac-label">Djela iz portfolija *</legend>
        {artworks.map((a) => (
          <label
            key={a.id}
            className="ac-check"
            style={{ display: "flex", padding: "0.35rem 0" }}
          >
            <input
              type="checkbox"
              checked={selected.includes(a.id)}
              onChange={() => toggleArtwork(a.id)}
            />
            <span>
              {a.title}
              {a.year_created && (
                <span className="ac-muted"> · {a.year_created}</span>
              )}
            </span>
          </label>
        ))}
      </fieldset>

      <label>
        Poruka organizatoru
        <textarea
          className="ac-input"
          rows={4}
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          placeholder="Ukratko se predstavite i objasnite zašto se prijavljujete."
        />
      </label>
      <div>
        <span className="ac-label">
          Dodatni materijali (poveznice, npr. PDF na Google Driveu)
        </span>
        {materials.map((m, i) => (
          <div
            key={i}
            className="ac-row"
            style={{ marginBottom: "0.5rem", flexWrap: "nowrap" }}
          >
            <input
              className="ac-input"
              style={{ flex: "1 1 0", minWidth: 0 }}
              placeholder="Naziv, npr. Životopis"
              value={m.name}
              maxLength={200}
              onChange={(e) => updateMaterial(i, "name", e.target.value)}
            />
            <input
              className="ac-input"
              style={{ flex: "2 1 0", minWidth: 0 }}
              type="url"
              placeholder="https://…"
              value={m.url}
              maxLength={500}
              onChange={(e) => updateMaterial(i, "url", e.target.value)}
            />
            <button
              type="button"
              className="ac-icon-btn"
              style={{ flexShrink: 0 }}
              onClick={() => removeMaterial(i)}
              aria-label="Ukloni materijal"
            >
              ✕
            </button>
          </div>
        ))}
        <button
          type="button"
          className="ac-btn ac-btn--small ac-btn--ghost"
          onClick={() =>
            setMaterials((prev) => [...prev, { name: "", url: "" }])
          }
        >
          + Dodaj materijal
        </button>
      </div>

      {error && <ErrorBox message={error} />}

      <div className="ac-row ac-row--end">
        <button
          type="button"
          className="ac-btn ac-btn--ghost"
          onClick={onCancel}
          disabled={sending}
        >
          Odustani
        </button>
        <button
          type="submit"
          className="ac-btn ac-btn--primary"
          disabled={sending}
        >
          {sending ? "Šaljem…" : "Pošalji prijavu"}
        </button>
      </div>
    </form>
  );
}
