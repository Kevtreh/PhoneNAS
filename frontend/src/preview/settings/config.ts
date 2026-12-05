export const channels = ['email', 'telegram', 'ntfy', 'sms'] as const
export type Channel = (typeof channels)[number]
export type DemoConfig = {
  version: 1
  theme: 'dark' | 'light'
  language: 'fr' | 'en'
  intervalSeconds: 5 | 10 | 30 | 60
  retentionDays: 1 | 7 | 30
  channels: Channel[]
}
export const defaultConfig: DemoConfig = {
  version: 1,
  theme: 'dark',
  language: 'fr',
  intervalSeconds: 5,
  retentionDays: 7,
  channels: [],
}
const keys = ['version', 'theme', 'language', 'intervalSeconds', 'retentionDays', 'channels']
export const maxConfigBytes = 4096
/** Closed schema: reject unknown keys, wrong types, duplicates, nested data and future versions. */
export function parseDemoConfig(text: string): DemoConfig {
  if (new TextEncoder().encode(text).length > maxConfigBytes) throw new Error('invalid-config')
  const value: unknown = JSON.parse(text)
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('invalid-config')
  const row = value as Record<string, unknown>
  if (
    Object.keys(row).length !== keys.length ||
    keys.some((key) => !Object.prototype.hasOwnProperty.call(row, key)) ||
    Object.keys(row).some((key) => !keys.includes(key)) ||
    row.version !== 1 ||
    !['dark', 'light'].includes(row.theme as string) ||
    !['fr', 'en'].includes(row.language as string) ||
    ![5, 10, 30, 60].includes(row.intervalSeconds as number) ||
    ![1, 7, 30].includes(row.retentionDays as number) ||
    !Array.isArray(row.channels) ||
    row.channels.length > channels.length ||
    row.channels.some((channel) => !channels.includes(channel)) ||
    new Set(row.channels).size !== row.channels.length
  )
    throw new Error('invalid-config')
  return {
    version: 1,
    theme: row.theme as DemoConfig['theme'],
    language: row.language as DemoConfig['language'],
    intervalSeconds: row.intervalSeconds as DemoConfig['intervalSeconds'],
    retentionDays: row.retentionDays as DemoConfig['retentionDays'],
    channels: [...row.channels] as Channel[],
  }
}
export function exportDemoConfig(config: DemoConfig): string {
  return JSON.stringify(parseDemoConfig(JSON.stringify(config)), null, 2)
}
