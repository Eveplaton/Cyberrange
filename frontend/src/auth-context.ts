import { createContext, useContext } from 'react'

export interface Me {
  id: number
  username: string
  role: string
}

export interface AuthCtx {
  me: Me | null
  loading: boolean
  setMe: (m: Me | null) => void
  logout: () => Promise<void>
}

export const AuthContext = createContext<AuthCtx>(null as unknown as AuthCtx)

export function useAuth() {
  return useContext(AuthContext)
}
