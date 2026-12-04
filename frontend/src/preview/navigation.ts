export const sections = [
  'Vue d’ensemble',
  'Monitoring',
  'Services',
  'Fichiers',
  'Alertes',
  'Sécurité',
  'Réseau',
  'Maintenance',
] as const
export type Section = (typeof sections)[number]
