import type { Role } from '../services/auth'

export interface AdminUser {
  id: number
  email: string
  display_name: string
  role: Role
  registration_complete: boolean
  is_active: boolean
  registered_at: string
  artist_profile: {
    first_name: string
    last_name: string
    biography?: string
    work_description?: string
    website_url?: string
    social_url?: string
  } | null
  organizer_profile: {
    name: string
    approved: boolean
    organization_type?: string
    description?: string
  } | null
}

export interface AdminOpportunity {
  id: number
  type?: string
  title: string
  description?: string
  status: string
  organizer_name?: string
  organizer_id: number
  organizer_active?: boolean
  organizer_approved?: boolean
  deadline?: string | null
  starts_at?: string | null
  ends_at?: string | null
  address?: string
  age_criteria?: string
  reward?: string
  created_at?: string
  published_at?: string | null
  field_name?: string
  deleted_at?: string | null
  deletion_reason?: string
}

export interface AdminArtwork {
  id: number
  title: string
  year_created?: number | null
  is_public?: boolean
  artist_id: number
  artist_name: string
  deleted_at?: string | null
  deletion_reason?: string
}

export interface NamedItem { id: number; name: string; active: boolean }
export interface SettingItem { setting_key: string; value: string }

export interface MonthlyReport {
  year: number
  month: number
  registered_artists: number
  published_opportunities: number
  submitted_applications: number
}

export const adminName = (u: AdminUser) =>
  u.artist_profile
    ? `${u.artist_profile.first_name} ${u.artist_profile.last_name}`.trim() || u.display_name
    : u.organizer_profile?.name || u.display_name || u.email
