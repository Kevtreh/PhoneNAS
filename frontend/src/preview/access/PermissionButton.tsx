import type { ButtonHTMLAttributes } from 'react'
import { useAccess } from './context'
import type { Action } from './policy'
export default function PermissionButton({
  action,
  disabled,
  onClick,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { action: Action }) {
  const access = useAccess()
  const denied = !access.can(action)
  return (
    <button
      {...props}
      disabled={disabled || denied}
      data-demo-permission={action}
      title={denied ? `Permission mock / demo permission: ${action}` : props.title}
      onClick={(event) => {
        if (access.require(action)) onClick?.(event)
      }}
    />
  )
}
