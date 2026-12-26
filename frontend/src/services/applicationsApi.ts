import { api } from './api'
import type { OrganizerApplication } from '../types/application'

// F-014, F-015: organizator pregledava prijave na svoje prilike i odlučuje o njima.
const BASE = '/api/opportunities'

// Backend za pregled prijava je gotov, pa su gumb „Prijave" i stranica prijava uključeni.
export const PREGLED_PRIJAVA_SPREMAN = true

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
