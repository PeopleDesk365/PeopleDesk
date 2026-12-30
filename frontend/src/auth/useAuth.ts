import { createContext, useContext } from 'react'
import type { Me, Permission } from '../api'

type Session = {
  user: Me | null
  reload: () => void
  signOut: () => void
}

export const AuthContext = createContext<Session | null>(null)

export function useAuth() {
  const session = useContext(AuthContext)
  if (!session) throw new Error('useAuth requires AuthProvider')
  return session
}

export function usePermission(permission: Permission) {
  return useAuth().user?.permissions?.includes(permission) ?? false
}
