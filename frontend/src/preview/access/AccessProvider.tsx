import { useRef, useState, type ReactNode } from 'react'
import { AccessContext } from './context'
import { allowed, roles, type Role, type Action } from './policy'
export default function AccessProvider({ children }: { children: ReactNode }) {
  const [role, setCurrentRole] = useState<Role>('admin')
  const [denied, setDenied] = useState<Action | null>(null)
  const latest = useRef(role)
  latest.current = role
  return (
    <AccessContext.Provider
      value={{
        role,
        setRole: (next) => {
          if (roles.includes(next)) {
            setCurrentRole(next)
            setDenied(null)
          }
        },
        can: (action) => allowed(role, action),
        require: (action) => {
          const ok = allowed(latest.current, action)
          if (!ok) setDenied(action)
          return ok
        },
        denied,
        clear: () => setDenied(null),
      }}
    >
      {children}
    </AccessContext.Provider>
  )
}
