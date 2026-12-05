/** Parse SSE records across arbitrary network chunk boundaries. */
export function parseEvents(buffer: string): { events: unknown[]; rest: string } {
  const parts = buffer.replace(/\r\n/g, '\n').split('\n\n')
  const rest = parts.pop() ?? ''
  const events: unknown[] = []
  for (const part of parts) {
    const data = part
      .split('\n')
      .filter((line) => line.startsWith('data:'))
      .map((line) => line.slice(5).trimStart())
      .join('\n')
    if (data) events.push(JSON.parse(data) as unknown)
  }
  return { events, rest }
}
