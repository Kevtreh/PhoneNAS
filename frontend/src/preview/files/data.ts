export type Item = {
  id: number
  parent: number
  name: string
  nameEn?: string
  kind: 'folder' | 'document' | 'image' | 'pdf'
  bytes: number
  favorite: boolean
  shared: boolean
  trashed: boolean
  day: number
}
export type Place = 'files' | 'recent' | 'favorites' | 'shared' | 'trash'
export type Action = 'preview' | 'share' | 'rename' | 'move' | 'delete' | 'new'
export const seed: Item[] = [
  {
    id: 1,
    parent: 0,
    name: 'Documents',
    kind: 'folder',
    bytes: 0,
    favorite: true,
    shared: false,
    trashed: false,
    day: 3,
  },
  {
    id: 2,
    parent: 0,
    name: 'Photos',
    nameEn: 'Pictures',
    kind: 'folder',
    bytes: 0,
    favorite: false,
    shared: false,
    trashed: false,
    day: 2,
  },
  {
    id: 3,
    parent: 0,
    name: 'Bienvenue.txt',
    nameEn: 'Welcome.txt',
    kind: 'document',
    bytes: 1024,
    favorite: false,
    shared: false,
    trashed: false,
    day: 4,
  },
  {
    id: 4,
    parent: 1,
    name: 'Rapport-hebdomadaire.txt',
    nameEn: 'Weekly-report.txt',
    kind: 'document',
    bytes: 2400,
    favorite: true,
    shared: true,
    trashed: false,
    day: 5,
  },
  {
    id: 5,
    parent: 1,
    name: 'Notes-projet.txt',
    nameEn: 'Project-notes.txt',
    kind: 'document',
    bytes: 780,
    favorite: false,
    shared: false,
    trashed: false,
    day: 2,
  },
  {
    id: 6,
    parent: 2,
    name: 'Paysage-demo.svg',
    nameEn: 'Landscape-demo.svg',
    kind: 'image',
    bytes: 460,
    favorite: false,
    shared: false,
    trashed: false,
    day: 1,
  },
  {
    id: 7,
    parent: 1,
    name: 'Rapport-demo.pdf',
    nameEn: 'Demo-report.pdf',
    kind: 'pdf',
    bytes: 1600,
    favorite: false,
    shared: false,
    trashed: false,
    day: 6,
  },
]
export const drawing =
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 360"><rect width="600" height="360" fill="#172554"/><circle cx="440" cy="90" r="40" fill="#fbbf24"/><path d="M0 360L200 100L400 360Z" fill="#14b8a6"/><path d="M200 360L420 180L600 360Z" fill="#0f766e"/><text x="20" y="335" fill="white" font-size="18">PhoneNAS · image fictive / synthetic image</text></svg>'

export const fileName = (item: Item, english: boolean) =>
  english ? (item.nameEn ?? item.name) : item.name
