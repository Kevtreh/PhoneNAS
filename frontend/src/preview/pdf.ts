/** Bounded one-page synthetic PDF. No parsing of uploaded or external documents. */
export function reportLines(english: boolean): string[] {
  return english
    ? [
        'PhoneNAS - Weekly demo report',
        'SYNTHETIC DATA - NOT A PRODUCTION REPORT',
        'Period: sample week, December 2026',
        'Router: simulated MikroTik',
        'DHCP clients: 12',
        'Hotspot sessions: 8',
        'Uplink: 98 Mb/s (synthetic)',
        'Configuration snapshots: simulated only',
        'No network measurements or personal data.',
        'Email delivery is simulated. No message is sent.',
      ]
    : [
        'PhoneNAS - Rapport hebdomadaire fictif',
        'DONNEES FICTIVES - PAS UN RAPPORT DE PRODUCTION',
        'Periode : semaine exemple, decembre 2026',
        'Routeur : MikroTik simule',
        'Clients DHCP : 12',
        'Sessions hotspot : 8',
        'Uplink : 98 Mb/s (fictif)',
        'Snapshots configuration : simulation uniquement',
        'Aucune mesure reseau ni donnee personnelle.',
        'Envoi e-mail simule. Aucun message envoye.',
      ]
}
export function createDemoPdf(lines: string[]): Uint8Array {
  if (lines.length > 24 || lines.some((line) => line.length > 120))
    throw new Error('Demo PDF limit')
  const ascii = (line: string) =>
    line
      .normalize('NFKD')
      .replace(/[^\x20-\x7e]/g, '')
      .replace(/[\\()]/g, '\\$&')
  const stream =
    'BT /F1 12 Tf 48 790 Td 22 TL\n' +
    lines.map((line, i) => `${i ? 'T* ' : ''}(${ascii(line)}) Tj`).join('\n') +
    '\nET\n'
  const objects = [
    '<< /Type /Catalog /Pages 2 0 R >>',
    '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
    '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
    '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
    `<< /Length ${stream.length} >>\nstream\n${stream}endstream`,
  ]
  let pdf = '%PDF-1.4\n'
  const offsets = [0]
  objects.forEach((object, i) => {
    offsets.push(pdf.length)
    pdf += `${i + 1} 0 obj\n${object}\nendobj\n`
  })
  const xref = pdf.length
  pdf += `xref\n0 6\n0000000000 65535 f \n${offsets
    .slice(1)
    .map((offset) => `${String(offset).padStart(10, '0')} 00000 n \n`)
    .join('')}trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`
  return new TextEncoder().encode(pdf)
}
export function demoPdfBlob(english: boolean): Blob {
  const bytes = createDemoPdf(reportLines(english))
  return new Blob([new Uint8Array(bytes)], { type: 'application/pdf' })
}
export function saveBlob(name: string, content: Blob) {
  const url = URL.createObjectURL(content)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = name
  anchor.click()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}
