import { createContext, useContext } from 'react'
import { allowed, type Action, type Role } from './policy'
export type Access = {
  role: Role
  setRole: (role: Role) => void
  can: (action: Action) => boolean
  require: (action: Action) => boolean
  denied: Action | null
  clear: () => void
}
export const AccessContext = createContext<Access>({
  role: 'admin',
  setRole: () => {},
  can: (action) => allowed('admin', action),
  require: (action) => allowed('admin', action),
  denied: null,
  clear: () => {},
})
export const useAccess = () => useContext(AccessContext)
