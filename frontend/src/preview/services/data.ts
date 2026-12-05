export type ServiceName = 'phonenas-api' | 'nginx' | 'rsync-backup'
export type Level = 'INFO' | 'WARN' | 'ERROR'
export type Message = 'ready' | 'check' | 'sample' | 'start' | 'stop' | 'restart'
export type LogEntry = { id: number; level: Level; message: Message }
export const serviceDetails: Record<
  ServiceName,
  { pid: number; minutes: number; port: number | null; protocol: 'TCP' | null }
> = {
  'phonenas-api': { pid: 4101, minutes: 135, port: 8000, protocol: 'TCP' },
  nginx: { pid: 4201, minutes: 180, port: 443, protocol: 'TCP' },
  'rsync-backup': { pid: 4301, minutes: 0, port: null, protocol: null },
}
export const initialLogs = (): Record<ServiceName, LogEntry[]> => ({
  'phonenas-api': [
    { id: 1, level: 'INFO', message: 'ready' },
    { id: 2, level: 'INFO', message: 'check' },
  ],
  nginx: [
    { id: 1, level: 'INFO', message: 'ready' },
    { id: 2, level: 'WARN', message: 'sample' },
  ],
  'rsync-backup': [{ id: 1, level: 'INFO', message: 'stop' }],
})
export function isServiceName(value: string): value is ServiceName {
  return Object.prototype.hasOwnProperty.call(serviceDetails, value)
}
