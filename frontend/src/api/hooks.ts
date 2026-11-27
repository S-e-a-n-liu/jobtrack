// React Query hooks: one per API operation.
// Think of React Query as a smart cache: `useQuery` reads (and caches) data,
// `useMutation` changes data and then tells the cache what's now stale.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from './client'
import type {
  AIStatus,
  Application,
  ApplicationInput,
  ApplicationSummary,
  Contact,
  ExtractResult,
  MatchResult,
  Note,
  Reminder,
  Stats,
  Status,
  TailorResult,
  User,
} from '../types'

export const keys = {
  me: ['me'] as const,
  apps: ['applications'] as const,
  app: (id: number) => ['applications', id] as const,
  stats: ['stats'] as const,
  reminders: ['reminders'] as const,
  resume: ['resume'] as const,
  aiStatus: ['ai-status'] as const,
}

/** After any application change, these views may be out of date. */
function useInvalidateApps() {
  const qc = useQueryClient()
  return () => {
    qc.invalidateQueries({ queryKey: keys.apps })
    qc.invalidateQueries({ queryKey: keys.stats })
    qc.invalidateQueries({ queryKey: keys.reminders })
  }
}

// ---------- Applications ----------
export const useApplications = () =>
  useQuery({ queryKey: keys.apps, queryFn: () => api<ApplicationSummary[]>('/applications') })

export const useApplication = (id: number) =>
  useQuery({ queryKey: keys.app(id), queryFn: () => api<Application>(`/applications/${id}`) })

export function useCreateApplication() {
  const invalidate = useInvalidateApps()
  return useMutation({
    mutationFn: (body: ApplicationInput) => api<Application>('/applications', { method: 'POST', body }),
    onSuccess: invalidate,
  })
}

export function useUpdateApplication(id: number) {
  const qc = useQueryClient()
  const invalidate = useInvalidateApps()
  return useMutation({
    mutationFn: (body: Partial<ApplicationInput>) =>
      api<Application>(`/applications/${id}`, { method: 'PATCH', body }),
    onSuccess: (app) => {
      qc.setQueryData(keys.app(id), app)
      invalidate()
    },
  })
}

export function useDeleteApplication() {
  const invalidate = useInvalidateApps()
  return useMutation({
    mutationFn: (id: number) => api<void>(`/applications/${id}`, { method: 'DELETE' }),
    onSuccess: invalidate,
  })
}

/** Drag & drop. Uses an "optimistic update": the card moves instantly,
 *  and if the server says no, we roll back. */
export function useMoveApplication() {
  const qc = useQueryClient()
  const invalidate = useInvalidateApps()
  return useMutation({
    mutationFn: ({ id, status, position }: { id: number; status: Status; position: number }) =>
      api<ApplicationSummary>(`/applications/${id}/move`, { method: 'POST', body: { status, position } }),
    onMutate: async ({ id, status, position }) => {
      await qc.cancelQueries({ queryKey: keys.apps })
      const previous = qc.getQueryData<ApplicationSummary[]>(keys.apps)
      if (previous) qc.setQueryData(keys.apps, moveLocally(previous, id, status, position))
      return { previous }
    },
    onError: (_err, _vars, ctx) => {
      if (ctx?.previous) qc.setQueryData(keys.apps, ctx.previous)
    },
    onSettled: (_data, _err, vars) => {
      invalidate()
      qc.invalidateQueries({ queryKey: keys.app(vars.id) })
    },
  })
}

/** Pure function (easy to unit test): the board after moving one card. */
export function moveLocally(
  apps: ApplicationSummary[],
  id: number,
  status: Status,
  position: number,
): ApplicationSummary[] {
  const card = apps.find((a) => a.id === id)
  if (!card) return apps
  const sortCol = (s: Status) =>
    apps.filter((a) => a.status === s && a.id !== id).sort((a, b) => a.position - b.position)

  const target = sortCol(status)
  target.splice(Math.max(0, Math.min(position, target.length)), 0, { ...card, status })
  const renumbered = new Map<number, ApplicationSummary>()
  target.forEach((a, i) => renumbered.set(a.id, { ...a, position: i }))
  if (card.status !== status) sortCol(card.status).forEach((a, i) => renumbered.set(a.id, { ...a, position: i }))

  return apps.map((a) => renumbered.get(a.id) ?? a)
}

// ---------- Notes & contacts ----------
export function useAddNote(appId: number) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (content: string) =>
      api<Note>(`/applications/${appId}/notes`, { method: 'POST', body: { content } }),
    onSuccess: () => qc.invalidateQueries({ queryKey: keys.app(appId) }),
  })
}

export function useDeleteNote(appId: number) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (noteId: number) => api<void>(`/applications/${appId}/notes/${noteId}`, { method: 'DELETE' }),
    onSuccess: () => qc.invalidateQueries({ queryKey: keys.app(appId) }),
  })
}

export function useAddContact(appId: number) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (body: Omit<Contact, 'id'>) =>
      api<Contact>(`/applications/${appId}/contacts`, { method: 'POST', body }),
    onSuccess: () => qc.invalidateQueries({ queryKey: keys.app(appId) }),
  })
}

export function useDeleteContact(appId: number) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (contactId: number) =>
      api<void>(`/applications/${appId}/contacts/${contactId}`, { method: 'DELETE' }),
    onSuccess: () => qc.invalidateQueries({ queryKey: keys.app(appId) }),
  })
}

// ---------- Stats & reminders ----------
export const useStats = () => useQuery({ queryKey: keys.stats, queryFn: () => api<Stats>('/stats') })

export const useReminders = () =>
  useQuery({ queryKey: keys.reminders, queryFn: () => api<Reminder[]>('/reminders') })

export function useReminderAction() {
  const invalidate = useInvalidateApps()
  return useMutation({
    mutationFn: ({ id, action }: { id: number; action: 'snooze' | 'dismiss' }) =>
      api(`/reminders/${id}/${action}`, { method: 'POST' }),
    onSuccess: invalidate,
  })
}

// ---------- Profile & resume ----------
export function useUpdateMe() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (body: Partial<Pick<User, 'full_name' | 'email_reminders'>>) =>
      api<User>('/users/me', { method: 'PATCH', body }),
    // Optimistic: toggles feel instant; roll back if the server rejects it.
    onMutate: async (body) => {
      // Update synchronously (before any await) so a controlled checkbox never flickers back.
      const previous = qc.getQueryData<User>(keys.me)
      if (previous) qc.setQueryData(keys.me, { ...previous, ...body })
      await qc.cancelQueries({ queryKey: keys.me })
      return { previous }
    },
    onError: (_e, _body, ctx) => ctx?.previous && qc.setQueryData(keys.me, ctx.previous),
    onSuccess: (user) => qc.setQueryData(keys.me, user),
  })
}

export const useChangePassword = () =>
  useMutation({
    mutationFn: (body: { current_password: string; new_password: string }) =>
      api<void>('/users/me/password', { method: 'POST', body }),
  })

export const useResume = () =>
  useQuery({ queryKey: keys.resume, queryFn: () => api<{ resume_text: string }>('/users/me/resume') })

export function useSaveResume() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (resume_text: string) =>
      api<{ resume_text: string }>('/users/me/resume', { method: 'PUT', body: { resume_text } }),
    onSuccess: (data) => {
      qc.setQueryData(keys.resume, data)
      qc.invalidateQueries({ queryKey: keys.me })
    },
  })
}

// ---------- AI ----------
export const useAIStatus = () =>
  useQuery({ queryKey: keys.aiStatus, queryFn: () => api<AIStatus>('/ai/status'), staleTime: Infinity })

export const useMatch = () =>
  useMutation({
    mutationFn: (body: { job_description: string; resume_text?: string }) =>
      api<MatchResult>('/ai/match', { method: 'POST', body }),
  })

export const useTailor = () =>
  useMutation({
    mutationFn: (body: { job_description: string; resume_text?: string; count?: number }) =>
      api<TailorResult>('/ai/tailor', { method: 'POST', body }),
  })

export const useExtract = () =>
  useMutation({
    mutationFn: (body: { url?: string; text?: string }) =>
      api<ExtractResult>('/ai/extract', { method: 'POST', body }),
  })
