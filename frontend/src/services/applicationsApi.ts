import { api } from './api'
import type { OrganizerApplication } from '../types/application'

// F-014, F-015: organizator pregledava prijave na svoje prilike i odlučuje o njima.
// PRIJEDLOG API-ja: backend za ovo još ne postoji. Ako backend izabere druge
// adrese ili nazive polja, mijenja se samo ova datoteka i types/application.ts.
const BASE = '/api/opportunities'

// Dok backend za pregled prijava ne postoji, stranica je skrivena: nema gumba „Prijave",
// a izravna adresa pokazuje da funkcija još nije dostupna. Kad backend bude gotov, staviti na true.
export const PREGLED_PRIJAVA_SPREMAN = false

export const applicationsApi = {
  forOpportunity: (opportunityId: number) =>
    api.get<OrganizerApplication[]>(`${BASE}/${opportunityId}/applications/`),

  accept: (id: number) =>
    api.post<OrganizerApplication>(`${BASE}/applications/${id}/accept/`),

  reject: (id: number, reason: string) =>
    api.post<OrganizerApplication>(`${BASE}/applications/${id}/reject/`, { reason }),

  requestInfo: (id: number, message: string) =>
    api.post<OrganizerApplication>(`${BASE}/applications/${id}/request-info/`, { message }),
}
