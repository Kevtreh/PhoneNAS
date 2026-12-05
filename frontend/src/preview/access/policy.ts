export const roles = ['admin', 'operator', 'reader'] as const
export type Role = (typeof roles)[number]
export const policy = {
  'services.control': 'operator',
  'files.write': 'operator',
  'alerts.respond': 'operator',
  'alerts.configure': 'admin',
  'maintenance.execute': 'operator',
  'maintenance.configure': 'admin',
  'network.manage': 'operator',
  'security.manage': 'admin',
  'settings.configure': 'admin',
} as const
export type Action = keyof typeof policy
export function allowed(role: Role, action: Action): boolean {
  if (!Object.prototype.hasOwnProperty.call(policy, action)) return false
  return role === 'admin' || (role === 'operator' && policy[action] === 'operator')
}
