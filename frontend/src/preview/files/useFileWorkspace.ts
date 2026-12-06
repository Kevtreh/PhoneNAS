import { useAccess } from '../access/context'
import { useProtectedState } from '../access/useProtectedState'
import { demoPdfBlob, saveBlob } from '../pdf'
import { useState, useRef, useEffect } from 'react'
import { seed, drawing, fileName, type Item, type Place, type Action } from './data'
function invalidCharacters(value: string) {
  return [...value].some(
    (character) => character.charCodeAt(0) < 32 || character === '/' || character === '\\',
  )
}

export function useFileWorkspace(english: boolean, onEvent: (message: string) => void) {
  const access = useAccess()
  const displayName = (item: Item) => fileName(item, english)
  const t = (fr: string, en: string) => (english ? en : fr)
  const [items, setItems] = useProtectedState<Item[]>('files.write', seed)
  const [place, setPlace] = useState<Place>('files')
  const [folder, setFolder] = useState(0)
  const [grid, setGrid] = useState(true)
  const [search, setSearch] = useState('')
  const [filter, setFilter] = useState('all')
  const [sort, setSort] = useState('name')
  const [selected, setSelected] = useState<number[]>([])
  const [menu, setMenu] = useState<number | null>(null)
  const [dialog, setDialog] = useState<{ action: Action; ids: number[] } | null>(null)
  const [name, setName] = useState('')
  const [target, setTarget] = useState(0)
  const [expires, setExpires] = useState('24 h')
  const [transfers, setTransfers] = useState<
    { id: number; progress: number; state?: 'running' | 'paused' | 'failed' }[]
  >([])
  const nextId = useRef(10)
  useEffect(() => {
    if (!transfers.some((row) => row.progress < 100 && (!row.state || row.state === 'running')))
      return
    const timer = window.setInterval(
      () =>
        setTransfers((rows) =>
          rows.map((row) =>
            row.state === 'paused' || row.state === 'failed'
              ? row
              : { ...row, progress: Math.min(100, row.progress + 25) },
          ),
        ),
      450,
    )
    return () => window.clearInterval(timer)
  }, [transfers])
  const byId = (id: number) => items.find((item) => item.id === id)
  function inside(id: number, ancestor: number): boolean {
    let current = byId(id)
    const visited = new Set<number>()
    while (current && !visited.has(current.id)) {
      if (current.id === ancestor) return true
      visited.add(current.id)
      current = byId(current.parent)
    }
    return false
  }
  function changePlace(value: Place, parent = 0) {
    setPlace(value)
    setFolder(parent)
    setSelected([])
    setMenu(null)
    setSearch('')
  }
  function open(action: Action, ids: number[]) {
    if (action !== 'preview' && !access.require('files.write')) return
    setMenu(null)
    setName(action === 'rename' ? (byId(ids[0]) ? displayName(byId(ids[0])!) : '') : '')
    setTarget(0)
    setDialog({ action, ids })
  }
  function update(ids: number[], patch: Partial<Item>) {
    if (!access.require('files.write')) return
    setItems((rows) => rows.map((row) => (ids.includes(row.id) ? { ...row, ...patch } : row)))
    setSelected([])
  }
  function trash(ids: number[]) {
    if (!access.require('files.write')) return
    const affected = items
      .filter((row) => ids.some((id) => inside(row.id, id)))
      .map((row) => row.id)
    update(affected, { trashed: true })
    setMenu(null)
    onEvent(t('Déplacé dans la corbeille fictive', 'Moved to synthetic trash'))
  }
  function restore(ids: number[]) {
    if (!access.require('files.write')) return
    setItems((rows) =>
      rows.map((row) => {
        if (!ids.includes(row.id)) return row
        const originalParent = rows.find((p) => p.id === row.parent)
        const parent =
          originalParent && (!originalParent.trashed || ids.includes(originalParent.id))
            ? row.parent
            : 0
        const collision = rows.some(
          (other) =>
            other.id !== row.id &&
            !other.trashed &&
            other.parent === parent &&
            displayName(other).toLowerCase() === displayName(row).toLowerCase(),
        )
        return {
          ...row,
          trashed: false,
          parent,
          name: collision ? `${displayName(row)} (restored-${row.id})` : row.name,
          nameEn: collision ? undefined : row.nameEn,
        }
      }),
    )
    setSelected([])
    onEvent(t('Restauration fictive terminée', 'Synthetic restore completed'))
  }
  function download(item: Item) {
    if (item.kind === 'pdf') {
      saveBlob(displayName(item), demoPdfBlob(english))
      return
    }
    const url = URL.createObjectURL(
      new Blob(
        [
          item.kind === 'image'
            ? drawing
            : `PhoneNAS DEMO\n${displayName(item)}\n${t('Document synthétique, aucune donnée privée.', 'Synthetic document, no private data.')}`,
        ],
        { type: item.kind === 'image' ? 'image/svg+xml' : 'text/plain' },
      ),
    )
    const link = document.createElement('a')
    link.href = url
    link.download = displayName(item)
    link.click()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    onEvent(t('Exemple fictif téléchargé', 'Synthetic sample downloaded'))
  }
  function submit() {
    if (!access.require('files.write')) return
    if (!dialog) return
    if (dialog.action === 'rename' || dialog.action === 'new') {
      const clean = name.trim()
      if (
        !clean ||
        clean === '.' ||
        clean === '..' ||
        invalidCharacters(clean) ||
        clean.length > 100
      )
        return
      const parent = dialog.action === 'new' ? folder : byId(dialog.ids[0])?.parent
      if (
        items.some(
          (item) =>
            !item.trashed &&
            item.parent === parent &&
            displayName(item).toLowerCase() === clean.toLowerCase() &&
            !dialog.ids.includes(item.id),
        )
      )
        return
      if (dialog.action === 'new')
        setItems((rows) => [
          ...rows,
          {
            id: nextId.current++,
            parent: folder,
            name: clean,
            kind: 'folder',
            bytes: 0,
            favorite: false,
            shared: false,
            trashed: false,
            day: 6,
          },
        ])
      else update(dialog.ids, { name: clean, nameEn: undefined })
    }
    if (dialog.action === 'move') {
      if (dialog.ids.some((id) => inside(target, id))) return
      const moving = items.filter((item) => dialog.ids.includes(item.id))
      if (
        moving.some((item) =>
          items.some(
            (other) =>
              !other.trashed &&
              other.parent === target &&
              displayName(other).toLowerCase() === displayName(item).toLowerCase() &&
              !dialog.ids.includes(other.id),
          ),
        )
      )
        return
      update(dialog.ids, { parent: target })
    }
    if (dialog.action === 'share') update(dialog.ids, { shared: true })
    if (dialog.action === 'delete') {
      setItems((rows) => rows.filter((row) => !dialog.ids.some((id) => inside(row.id, id))))
      setSelected([])
    }
    onEvent(t('Modification fictive enregistrée en mémoire', 'Synthetic change saved in memory'))
    setDialog(null)
  }
  const visible = items
    .filter((item) => {
      if (place === 'trash' ? !item.trashed : item.trashed) return false
      if (place === 'files' && item.parent !== folder) return false
      if (place === 'recent' && item.kind === 'folder') return false
      if (place === 'favorites' && !item.favorite) return false
      if (place === 'shared' && !item.shared) return false
      return (
        displayName(item).toLowerCase().includes(search.toLowerCase()) &&
        (filter === 'all' || item.kind === filter)
      )
    })
    .sort((a, b) =>
      sort === 'size'
        ? b.bytes - a.bytes
        : sort === 'date'
          ? b.day - a.day
          : Number(b.kind === 'folder') - Number(a.kind === 'folder') ||
            displayName(a).localeCompare(displayName(b), english ? 'en' : 'fr'),
    )
  const breadcrumbs: Item[] = []
  let ancestor = byId(folder)
  while (ancestor && breadcrumbs.length < items.length) {
    breadcrumbs.unshift(ancestor)
    ancestor = byId(ancestor.parent)
  }
  const active = dialog ? byId(dialog.ids[0]) : undefined
  const validationError =
    dialog &&
    ['rename', 'new'].includes(dialog.action) &&
    (!name.trim() ||
      name.trim() === '.' ||
      name.trim() === '..' ||
      invalidCharacters(name) ||
      name.length > 100 ||
      items.some(
        (item) =>
          !item.trashed &&
          item.parent === (dialog.action === 'new' ? folder : active?.parent) &&
          displayName(item).toLowerCase() === name.trim().toLowerCase() &&
          !dialog.ids.includes(item.id),
      ))
  const moveError =
    dialog?.action === 'move' &&
    (dialog.ids.some((id) => inside(target, id)) ||
      items
        .filter((item) => dialog.ids.includes(item.id))
        .some((item) =>
          items.some(
            (other) =>
              !other.trashed &&
              other.parent === target &&
              displayName(other).toLowerCase() === displayName(item).toLowerCase() &&
              !dialog.ids.includes(other.id),
          ),
        ))
  const navigation: [Place, string][] = [
    ['files', t('Mes fichiers', 'My files')],
    ['recent', t('Récents', 'Recent')],
    ['favorites', t('Favoris', 'Starred')],
    ['shared', t('Partagés', 'Shared')],
    ['trash', `${t('Corbeille', 'Trash')} (${items.filter((item) => item.trashed).length})`],
  ]
  return {
    english,
    displayName,
    access,
    t,
    items,
    setItems,
    place,
    folder,
    grid,
    setGrid,
    search,
    setSearch,
    filter,
    setFilter,
    sort,
    setSort,
    selected,
    setSelected,
    menu,
    setMenu,
    dialog,
    setDialog,
    name,
    setName,
    target,
    setTarget,
    expires,
    setExpires,
    transfers,
    setTransfers,
    nextId,
    byId,
    inside,
    changePlace,
    open,
    update,
    trash,
    restore,
    download,
    submit,
    visible,
    breadcrumbs,
    active,
    validationError,
    moveError,
    navigation,
  }
}
export type FileModel = ReturnType<typeof useFileWorkspace>
