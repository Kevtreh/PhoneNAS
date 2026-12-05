import { useState, type Dispatch, type SetStateAction } from 'react'
import { useAccess } from './context'
import type { Action } from './policy'
/** UI simulation only. Recheck at dispatch, never replace backend authorization. */
export function useProtectedState<T>(
  action: Action,
  initial: T | (() => T),
): [T, Dispatch<SetStateAction<T>>] {
  const [value, setValue] = useState(initial)
  const access = useAccess()
  return [
    value,
    (next) => {
      if (access.require(action)) setValue(next)
    },
  ]
}
