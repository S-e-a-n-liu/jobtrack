// Auth state shared across the whole app (React Context = a global "who's logged in").

import { useCallback, useEffect, type ReactNode } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { api, tokenStore } from '../api/client'
import { keys } from '../api/hooks'
import type { User } from '../types'
import { AuthContext } from './context'

export function AuthProvider({ children }: { children: ReactNode }) {
  const qc = useQueryClient()
  const me = useQuery({
    queryKey: keys.me,
    queryFn: () => (tokenStore.get() ? api<User>('/users/me') : Promise.resolve(null)),
    retry: false,
  })

  // Drop every cached query except "me" (the next user must not see old data).
  // We keep "me" itself because the app is subscribed to it; removing it would
  // leave the UI listening to a query that no longer exists.
  const dropUserData = useCallback(
    () => qc.removeQueries({ predicate: (q) => q.queryKey[0] !== keys.me[0] }),
    [qc],
  )

  const logout = useCallback(() => {
    tokenStore.clear()
    dropUserData()
    qc.setQueryData(keys.me, null)
  }, [qc, dropUserData])

  // The API client fires this when a token stops working.
  useEffect(() => {
    window.addEventListener('jobtrack:logout', logout)
    return () => window.removeEventListener('jobtrack:logout', logout)
  }, [logout])

  const login = async (email: string, password: string) => {
    const { access_token } = await api<{ access_token: string }>('/auth/login', {
      method: 'POST',
      form: { username: email, password },
    })
    tokenStore.set(access_token)
    dropUserData()
    await qc.refetchQueries({ queryKey: keys.me })
  }

  const register = async (email: string, password: string, fullName: string) => {
    await api('/auth/register', { method: 'POST', body: { email, password, full_name: fullName } })
    await login(email, password)
  }

  return (
    <AuthContext.Provider value={{ user: me.data ?? null, loading: me.isLoading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  )
}
