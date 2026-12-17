import { createContext, useContext } from 'react'

export interface Me {
  id: number
  username: string
  role: string
  permissions: string[]
}

export interface AuthCtx {
  me: Me | null
  loading: boolean
  setMe: (m: Me | null) => void
  logout: () => Promise<void>
}

export const AuthContext = createContext<AuthCtx>(null as unknown as AuthCtx)

export function useAuth() {  // 读取当前 AuthContext（me/setMe/logout）
  return useContext(AuthContext)
}

export function can(me: Me | null, code: string): boolean {  // 判断当前用户是否拥有某权限 code
  return !!me && Array.isArray(me.permissions) && me.permissions.includes(code)
}
