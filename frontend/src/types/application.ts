// Prijave na prilike iz perspektive organizatora (F-014, F-015).
// Statusi odgovaraju modelu Application u backend/opportunities/models.py.
export type ApplicationStatus = 'submitted' | 'in_review' | 'needs_info' | 'accepted' | 'rejected'

export const APPLICATION_STATUS_LABELS: Record<ApplicationStatus, string> = {
  submitted: 'Predana',
  in_review: 'U pregledu',
  needs_info: 'Potrebna dopuna',
  accepted: 'Prihvaćena',
  rejected: 'Odbijena',
}

// O prijavi se još odlučuje; prihvaćena i odbijena su konačne.
export const OPEN_STATUSES: ApplicationStatus[] = ['submitted', 'in_review', 'needs_info']

export type ApplicationArtwork = {
  id: number
  title: string
  year_created?: number | null
  technique?: string
  files?: { id: number; url: string; file_type: string }[]
}

export type ApplicationMaterial = { id?: number; name: string; url: string }

export type OrganizerApplication = {
  id: number
  status: ApplicationStatus
  message: string
  submitted_at: string
  rejection_reason: string
  info_request: string // što organizator traži u dopuni (F-015)
  artist: { id: number; name: string }
  artworks: ApplicationArtwork[]
  materials: ApplicationMaterial[]
}
