import { api } from './api'
import { errMsg } from './artistApi'
import type {
  AdminArtwork, AdminOpportunity, AdminUser, MonthlyReport, NamedItem, SettingItem,
} from '../types/admin'

export { errMsg }

// Ako backend straniči rezultate ({count, next, results}), dohvaćamo sve stranice.
type Page<T> = { results: T[]; next?: string | null }

const toRelative = (u: string) => {
  const x = new URL(u, window.location.origin)
  return x.pathname + x.search
}

async function fetchAll<T>(url: string): Promise<T[]> {
  const out: T[] = []
  let next: string | null = url
  while (next) {
    const d: T[] | Page<T> = await api.get<T[] | Page<T>>(next)
    if (Array.isArray(d)) { out.push(...d); break }
    out.push(...d.results)
    next = d.next ? toRelative(d.next) : null
  }
  return out
}

const qs = (p: Record<string, string | number | boolean | undefined>) => {
  const u = new URLSearchParams()
  for (const [k, v] of Object.entries(p)) if (v !== undefined && v !== '') u.set(k, String(v))
  const s = u.toString()
  return s ? `?${s}` : ''
}

const B = '/api/administration'

export type UserFilters = { role?: string; is_active?: string; approved?: string; search?: string }

export const adminApi = {
  users: {
    list: async (f: UserFilters) => fetchAll<AdminUser>(`${B}/users/${qs(f)}`),
    get: (id: number) => api.get<AdminUser>(`${B}/users/${id}/`),
    update: (id: number, body: unknown) => api.patch<AdminUser>(`${B}/users/${id}/`, body),
    remove: (id: number) => api.delete<void>(`${B}/users/${id}/`),
    block: (id: number) => api.post<AdminUser>(`${B}/users/${id}/block/`),
    unblock: (id: number) => api.post<AdminUser>(`${B}/users/${id}/unblock/`),
    approve: (id: number) => api.post<AdminUser>(`${B}/users/${id}/approve/`),
    revokeApproval: (id: number) => api.post<AdminUser>(`${B}/users/${id}/revoke-approval/`),
  },

  opportunities: {
    list: async (f: { status?: string; search?: string; deleted?: boolean }) =>
      fetchAll<AdminOpportunity>(`${B}/opportunities/${qs({ ...f, deleted: f.deleted ? 'true' : undefined })}`),
    get: (id: number) => api.get<AdminOpportunity>(`${B}/opportunities/${id}/`),
    remove: (id: number, reason: string) => api.delete<void>(`${B}/opportunities/${id}/`, { reason }),
  },

  artworks: {
    list: async (f: { search?: string; deleted?: boolean }) =>
      fetchAll<AdminArtwork>(`${B}/artworks/${qs({ ...f, deleted: f.deleted ? 'true' : undefined })}`),
    remove: (id: number, reason: string) => api.delete<void>(`${B}/artworks/${id}/`, { reason }),
  },

  artFields: {
    list: async () => fetchAll<NamedItem>(`${B}/art-fields/`),
    create: (name: string) => api.post<NamedItem>(`${B}/art-fields/`, { name }),
    update: (id: number, patch: { name?: string; active?: boolean }) => api.patch<NamedItem>(`${B}/art-fields/${id}/`, patch),
  },

  criteria: {
    list: async () => fetchAll<NamedItem>(`${B}/search-criteria/`),
    create: (name: string) => api.post<NamedItem>(`${B}/search-criteria/`, { name, active: true }),
    update: (id: number, patch: { name?: string; active?: boolean }) => api.patch<NamedItem>(`${B}/search-criteria/${id}/`, patch),
    remove: (id: number) => api.delete<void>(`${B}/search-criteria/${id}/`),
  },

  settings: {
    list: async () => fetchAll<SettingItem>(`${B}/settings/`),
    create: (setting_key: string, value: string) => api.post<SettingItem>(`${B}/settings/`, { setting_key, value }),
    update: (key: string, value: string) => api.patch<SettingItem>(`${B}/settings/${encodeURIComponent(key)}/`, { value }),
    remove: (key: string) => api.delete<void>(`${B}/settings/${encodeURIComponent(key)}/`),
  },

  reports: {
    monthly: (year?: number, month?: number) => api.get<MonthlyReport>(`${B}/reports/monthly/${qs({ year, month })}`),
  },
}
