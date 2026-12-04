import { useEffect, useRef, useState } from 'react'
import {
  ArrowDownToLine,
  ChevronRight,
  FileText,
  Folder,
  Grid2X2,
  HardDrive,
  Image,
  List,
  MoreHorizontal,
  Search,
  Star,
  Trash2,
  Upload,
  X,
} from 'lucide-react'

type Item = {
  id: number
  parent: number
  name: string
  kind: 'folder' | 'document' | 'image'
  bytes: number
  favorite: boolean
  shared: boolean
  trashed: boolean
  day: number
}
type Place = 'files' | 'recent' | 'favorites' | 'shared' | 'trash'
type Action = 'preview' | 'share' | 'rename' | 'move' | 'delete' | 'new'
const seed: Item[] = [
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
    kind: 'image',
    bytes: 460,
    favorite: false,
    shared: false,
    trashed: false,
    day: 1,
  },
]
const drawing =
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 360"><rect width="600" height="360" fill="#172554"/><circle cx="440" cy="90" r="40" fill="#fbbf24"/><path d="M0 360L200 100L400 360Z" fill="#14b8a6"/><path d="M200 360L420 180L600 360Z" fill="#0f766e"/><text x="20" y="335" fill="white" font-size="18">PhoneNAS · image fictive / synthetic image</text></svg>'
const btn =
  'rounded-lg border border-slate-700 px-3 py-2 text-xs transition hover:border-teal-400 hover:bg-slate-800 disabled:opacity-40'
const input =
  'w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-200'

function invalidCharacters(value: string) {
  return [...value].some(
    (character) => character.charCodeAt(0) < 32 || character === '/' || character === '\\',
  )
}

export default function FileWorkspace({
  english,
  onEvent,
}: {
  english: boolean
  onEvent: (message: string) => void
}) {
  const t = (fr: string, en: string) => (english ? en : fr)
  const [items, setItems] = useState<Item[]>(seed)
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
  const [transfers, setTransfers] = useState<{ id: number; progress: number }[]>([])
  const nextId = useRef(10)
  const modal = useRef<HTMLDivElement>(null)
  const previousFocus = useRef<HTMLElement | null>(null)
  useEffect(() => {
    if (!dialog) return
    previousFocus.current = document.activeElement as HTMLElement
    modal.current?.querySelector<HTMLElement>('button, input, select')?.focus()
    return () => previousFocus.current?.focus()
  }, [dialog])
  useEffect(() => {
    if (!transfers.some((row) => row.progress < 100)) return
    const timer = window.setInterval(
      () =>
        setTransfers((rows) =>
          rows.map((row) => ({ ...row, progress: Math.min(100, row.progress + 25) })),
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
    setMenu(null)
    setName(action === 'rename' ? (byId(ids[0])?.name ?? '') : '')
    setTarget(0)
    setDialog({ action, ids })
  }
  function update(ids: number[], patch: Partial<Item>) {
    setItems((rows) => rows.map((row) => (ids.includes(row.id) ? { ...row, ...patch } : row)))
    setSelected([])
  }
  function trash(ids: number[]) {
    const affected = items
      .filter((row) => ids.some((id) => inside(row.id, id)))
      .map((row) => row.id)
    update(affected, { trashed: true })
    setMenu(null)
    onEvent(t('Déplacé dans la corbeille fictive', 'Moved to synthetic trash'))
  }
  function restore(ids: number[]) {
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
            other.name.toLowerCase() === row.name.toLowerCase(),
        )
        return {
          ...row,
          trashed: false,
          parent,
          name: collision ? `${row.name} (restored-${row.id})` : row.name,
        }
      }),
    )
    setSelected([])
    onEvent(t('Restauration fictive terminée', 'Synthetic restore completed'))
  }
  function download(item: Item) {
    const url = URL.createObjectURL(
      new Blob(
        [
          item.kind === 'image'
            ? drawing
            : `PhoneNAS DEMO\n${item.name}\nDocument synthétique, aucune donnée privée.`,
        ],
        { type: item.kind === 'image' ? 'image/svg+xml' : 'text/plain' },
      ),
    )
    const link = document.createElement('a')
    link.href = url
    link.download = item.name
    link.click()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    onEvent(t('Exemple fictif téléchargé', 'Synthetic sample downloaded'))
  }
  function submit() {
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
            item.name.toLowerCase() === clean.toLowerCase() &&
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
      else update(dialog.ids, { name: clean })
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
              other.name.toLowerCase() === item.name.toLowerCase() &&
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
        item.name.toLowerCase().includes(search.toLowerCase()) &&
        (filter === 'all' || item.kind === filter)
      )
    })
    .sort((a, b) =>
      sort === 'size'
        ? b.bytes - a.bytes
        : sort === 'date'
          ? b.day - a.day
          : Number(b.kind === 'folder') - Number(a.kind === 'folder') ||
            a.name.localeCompare(b.name),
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
          item.name.toLowerCase() === name.trim().toLowerCase() &&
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
              other.name.toLowerCase() === item.name.toLowerCase() &&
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
  return (
    <section
      aria-label={t('Explorateur de fichiers', 'File explorer')}
      className="overflow-hidden rounded-2xl border border-slate-800 bg-slate-900/60"
    >
      <div className="flex flex-col lg:flex-row">
        <aside className="border-b border-slate-800 p-4 lg:w-48 lg:shrink-0 lg:border-b-0 lg:border-r">
          <p className="mb-4 text-xs uppercase tracking-widest text-slate-500">PhoneNAS Drive</p>
          <nav
            aria-label={t('Emplacements', 'Locations')}
            className="flex flex-wrap gap-1 lg:flex-col"
          >
            {navigation.map(([key, label]) => (
              <button
                key={key}
                onClick={() => changePlace(key)}
                aria-current={place === key ? 'page' : undefined}
                className={`rounded-lg px-3 py-3 text-left text-sm ${place === key ? 'bg-teal-400/10 text-teal-300' : 'text-slate-400 hover:bg-slate-800'}`}
              >
                {label}
              </button>
            ))}
          </nav>
          <div className="mt-6 border-t border-slate-800 pt-4 text-xs text-slate-500">
            <HardDrive size={18} className="mb-2 text-teal-400" />
            {t('Stockage simulé', 'Simulated storage')}
            <p className="mt-2">84 / 128 Go · USB 32 Go</p>
            <p className="mt-3 text-amber-200/80">
              {t(
                'En mémoire uniquement. Aucun fichier personnel importé.',
                'In memory only. No personal files imported.',
              )}
            </p>
          </div>
        </aside>
        <div className="min-w-0 flex-1 p-4 md:p-6">
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2 text-sm">
              <button
                className="text-slate-400 hover:text-teal-300"
                onClick={() => changePlace('files')}
              >
                {t('Mon stockage', 'My storage')}
              </button>
              {place === 'files' ? (
                breadcrumbs.map((item) => (
                  <span key={item.id} className="flex items-center gap-2">
                    <ChevronRight size={14} />
                    <button onClick={() => changePlace('files', item.id)}>{item.name}</button>
                  </span>
                ))
              ) : (
                <>
                  <ChevronRight size={14} />
                  <span>{navigation.find(([key]) => key === place)?.[1]}</span>
                </>
              )}
            </div>
            <div className="flex gap-1">
              <button
                aria-label={t('Vue grille', 'Grid view')}
                aria-pressed={grid}
                className={`${btn} ${grid ? 'text-teal-300' : ''}`}
                onClick={() => setGrid(true)}
              >
                <Grid2X2 size={16} />
              </button>
              <button
                aria-label={t('Vue liste', 'List view')}
                aria-pressed={!grid}
                className={`${btn} ${!grid ? 'text-teal-300' : ''}`}
                onClick={() => setGrid(false)}
              >
                <List size={16} />
              </button>
            </div>
          </div>
          <div className="mb-4 flex flex-wrap items-center gap-2">
            {place === 'files' && (
              <>
                <button
                  className="flex items-center gap-2 rounded-lg bg-teal-400 px-3 py-2 text-xs font-semibold text-slate-950 hover:bg-teal-300"
                  onClick={() => {
                    const id = nextId.current++
                    setItems((rows) => [
                      ...rows,
                      {
                        id,
                        parent: folder,
                        name: `Exemple-${id}.txt`,
                        kind: 'document',
                        bytes: 1024,
                        favorite: false,
                        shared: false,
                        trashed: false,
                        day: 6,
                      },
                    ])
                    setTransfers((rows) => [{ id, progress: 0 }, ...rows].slice(0, 3))
                    onEvent(
                      t(
                        'Ajout synthétique, aucun téléversement réel',
                        'Synthetic addition, no actual upload',
                      ),
                    )
                  }}
                >
                  <Upload size={15} />
                  {t('Ajouter un exemple', 'Add sample')}
                </button>
                <button className={btn} onClick={() => open('new', [])}>
                  {t('Nouveau dossier', 'New folder')}
                </button>
              </>
            )}
            <label className="relative min-w-40 flex-1">
              <Search size={15} className="absolute left-3 top-2.5 text-slate-500" />
              <input
                className={`${input} pl-9`}
                aria-label={t('Rechercher un fichier', 'Search files')}
                placeholder={t('Rechercher dans cette vue…', 'Search this view…')}
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value)
                  setSelected([])
                }}
              />
            </label>
            <select
              aria-label={t('Filtrer par type', 'Filter by type')}
              className={`${input} w-auto`}
              value={filter}
              onChange={(e) => {
                setFilter(e.target.value)
                setSelected([])
              }}
            >
              <option value="all">{t('Tous les types', 'All types')}</option>
              <option value="folder">{t('Dossiers', 'Folders')}</option>
              <option value="document">Documents</option>
              <option value="image">Images</option>
            </select>
            <select
              aria-label={t('Trier', 'Sort')}
              className={`${input} w-auto`}
              value={sort}
              onChange={(e) => setSort(e.target.value)}
            >
              <option value="name">{t('Nom A–Z', 'Name A–Z')}</option>
              <option value="date">{t('Plus récents', 'Newest')}</option>
              <option value="size">{t('Taille', 'Size')}</option>
            </select>
          </div>
          <div className="mb-4 flex flex-wrap items-center gap-2 rounded-lg bg-slate-950/60 p-3 text-xs">
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                aria-label={t('Tout sélectionner', 'Select all')}
                checked={visible.length > 0 && visible.every((item) => selected.includes(item.id))}
                onChange={(e) =>
                  setSelected(e.target.checked ? visible.map((item) => item.id) : [])
                }
              />
              {selected.length
                ? `${selected.length} ${t('sélectionné(s)', 'selected')}`
                : `${visible.length} ${t('élément(s)', 'items')}`}
            </label>
            {selected.length > 0 &&
              (place === 'trash' ? (
                <>
                  <button className={btn} onClick={() => restore(selected)}>
                    {t('Restaurer', 'Restore')}
                  </button>
                  <button className={btn} onClick={() => open('delete', selected)}>
                    {t('Supprimer définitivement', 'Delete permanently')}
                  </button>
                </>
              ) : (
                <>
                  <button className={btn} onClick={() => open('move', selected)}>
                    {t('Déplacer', 'Move')}
                  </button>
                  <button className={btn} onClick={() => trash(selected)}>
                    {t('Corbeille', 'Trash')}
                  </button>
                </>
              ))}
          </div>
          {!visible.length && (
            <div className="rounded-xl border border-dashed border-slate-700 py-16 text-center">
              <Folder className="mx-auto mb-4 text-slate-500" size={36} />
              <h3>{t('Aucun fichier ici', 'No files here')}</h3>
              <p className="mt-2 text-xs text-slate-500">
                {t(
                  'Changez les filtres ou ajoutez un exemple fictif.',
                  'Change filters or add a synthetic sample.',
                )}
              </p>
            </div>
          )}
          <div
            className={grid ? 'grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-3' : 'space-y-2'}
          >
            {visible.map((item) => {
              const Icon =
                item.kind === 'folder' ? Folder : item.kind === 'image' ? Image : FileText
              return (
                <article
                  key={item.id}
                  className={`relative rounded-xl border p-3 ${selected.includes(item.id) ? 'border-teal-500 bg-teal-950/20' : 'border-slate-800 bg-slate-900'} ${grid ? '' : 'flex flex-wrap items-center gap-3'}`}
                >
                  <div className={`flex items-center justify-between ${grid ? 'mb-3' : ''}`}>
                    <input
                      type="checkbox"
                      aria-label={`${t('Sélectionner', 'Select')} ${item.name}`}
                      checked={selected.includes(item.id)}
                      onChange={(e) =>
                        setSelected((ids) =>
                          e.target.checked ? [...ids, item.id] : ids.filter((id) => id !== item.id),
                        )
                      }
                    />
                    {grid && (
                      <button
                        aria-label={`${t('Favori', 'Favorite')} ${item.name}`}
                        className={item.favorite ? 'text-amber-300' : 'text-slate-600'}
                        onClick={() => update([item.id], { favorite: !item.favorite })}
                      >
                        <Star size={15} fill={item.favorite ? 'currentColor' : 'none'} />
                      </button>
                    )}
                  </div>
                  <button
                    className={`min-w-0 text-left ${grid ? 'w-full' : 'flex flex-1 items-center gap-3'}`}
                    onClick={() =>
                      item.kind === 'folder' && place !== 'trash'
                        ? changePlace('files', item.id)
                        : place !== 'trash' && open('preview', [item.id])
                    }
                  >
                    <div
                      className={`flex items-center justify-center rounded-lg ${grid ? 'mb-4 h-24 bg-slate-950/60' : 'h-10 w-10 shrink-0'}`}
                    >
                      <Icon
                        size={grid ? 44 : 26}
                        className={
                          item.kind === 'folder'
                            ? 'text-amber-300'
                            : item.kind === 'image'
                              ? 'text-violet-300'
                              : 'text-sky-300'
                        }
                      />
                    </div>
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium">{item.name}</p>
                      <p className="mt-1 text-xs text-slate-500">
                        {item.kind === 'folder'
                          ? `${items.filter((child) => child.parent === item.id && !child.trashed).length} ${t('éléments', 'items')}`
                          : `${(item.bytes / 1024).toFixed(1)} Ko`}{' '}
                        · {item.shared ? t('Partagé · ', 'Shared · ') : ''}
                        {t('déc.', 'Dec.')} {item.day}
                      </p>
                    </div>
                  </button>
                  <div className={`mt-3 flex gap-2 ${grid ? 'justify-end' : 'ml-auto'}`}>
                    {place === 'trash' ? (
                      <button className={btn} onClick={() => restore([item.id])}>
                        {t('Restaurer', 'Restore')}
                      </button>
                    ) : (
                      <>
                        <button
                          aria-label={`${t('Partager', 'Share')} ${item.name}`}
                          className={btn}
                          onClick={() => open('share', [item.id])}
                        >
                          {t('Partager', 'Share')}
                        </button>
                        <button
                          aria-label={`${t('Actions pour', 'Actions for')} ${item.name}`}
                          aria-expanded={menu === item.id}
                          className={btn}
                          onClick={() => setMenu(menu === item.id ? null : item.id)}
                        >
                          <MoreHorizontal size={16} />
                        </button>
                      </>
                    )}
                  </div>
                  {menu === item.id && (
                    <div className="absolute right-3 top-12 z-10 min-w-44 rounded-xl border border-slate-700 bg-slate-950 p-2 shadow-xl">
                      {item.kind !== 'folder' && (
                        <button
                          className="block w-full rounded p-2 text-left text-xs hover:bg-slate-800"
                          onClick={() => {
                            download(item)
                            setMenu(null)
                          }}
                        >
                          {t('Télécharger', 'Download')}
                        </button>
                      )}
                      {(['rename', 'move'] as const).map((action) => (
                        <button
                          key={action}
                          className="block w-full rounded p-2 text-left text-xs hover:bg-slate-800"
                          onClick={() => open(action, [item.id])}
                        >
                          {action === 'rename' ? t('Renommer', 'Rename') : t('Déplacer', 'Move')}
                        </button>
                      ))}
                      <button
                        className="block w-full rounded p-2 text-left text-xs hover:bg-slate-800"
                        onClick={() => {
                          update([item.id], { favorite: !item.favorite })
                          setMenu(null)
                        }}
                      >
                        {t('Basculer favori', 'Toggle favorite')}
                      </button>
                      <button
                        className="flex w-full items-center gap-2 rounded p-2 text-left text-xs text-rose-300 hover:bg-slate-800"
                        onClick={() => trash([item.id])}
                      >
                        <Trash2 size={13} />
                        {t('Corbeille', 'Trash')}
                      </button>
                    </div>
                  )}
                </article>
              )
            })}
          </div>
          {transfers.length > 0 && (
            <section
              aria-label={t('Transferts simulés', 'Simulated transfers')}
              className="mt-5 rounded-xl border border-slate-700 p-4"
            >
              <div className="mb-3 flex items-center justify-between text-sm">
                <h3>{t('Transferts simulés', 'Simulated transfers')}</h3>
                <button
                  aria-label={t('Fermer les transferts', 'Close transfers')}
                  onClick={() => setTransfers([])}
                >
                  <X size={16} />
                </button>
              </div>
              {transfers.map((row) => (
                <div key={row.id} className="mt-2 text-xs text-slate-400">
                  <p>
                    {byId(row.id)?.name ?? 'Exemple'} · {row.progress}%
                  </p>
                  <progress
                    aria-label={`Transfert ${row.id}`}
                    max="100"
                    value={row.progress}
                    className="mt-1 h-1 w-full accent-teal-400"
                  />
                </div>
              ))}
            </section>
          )}
        </div>
      </div>
      {dialog && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4"
          onClick={(e) => {
            if (e.target === e.currentTarget) setDialog(null)
          }}
        >
          <div
            ref={modal}
            role="dialog"
            aria-modal="true"
            aria-labelledby="file-dialog-title"
            className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-2xl border border-slate-700 bg-slate-900 p-6 shadow-2xl"
            onKeyDown={(e) => {
              if (e.key === 'Escape') setDialog(null)
              if (e.key === 'Tab') {
                const nodes = modal.current?.querySelectorAll<HTMLElement>(
                  'button:not(:disabled), input, select',
                )
                if (nodes?.length) {
                  const first = nodes[0],
                    last = nodes[nodes.length - 1]
                  if (e.shiftKey && document.activeElement === first) {
                    e.preventDefault()
                    last.focus()
                  } else if (!e.shiftKey && document.activeElement === last) {
                    e.preventDefault()
                    first.focus()
                  }
                }
              }
            }}
          >
            <div className="mb-5 flex items-center justify-between gap-3">
              <h2 id="file-dialog-title" className="text-lg font-semibold">
                {
                  {
                    preview: t('Aperçu', 'Preview'),
                    share: t('Partager', 'Share'),
                    rename: t('Renommer', 'Rename'),
                    move: t('Déplacer', 'Move'),
                    delete: t('Suppression définitive', 'Permanent deletion'),
                    new: t('Nouveau dossier', 'New folder'),
                  }[dialog.action]
                }
              </h2>
              <button
                aria-label={t('Fermer la fenêtre', 'Close dialog')}
                onClick={() => setDialog(null)}
              >
                <X size={20} />
              </button>
            </div>
            {dialog.action === 'preview' && active && (
              <>
                <p className="mb-4 break-all text-sm text-slate-400">{active.name}</p>
                {active.kind === 'image' ? (
                  <svg
                    role="img"
                    aria-label={t('Paysage fictif', 'Synthetic landscape')}
                    viewBox="0 0 600 360"
                    className="w-full rounded-lg"
                  >
                    <rect width="600" height="360" fill="#172554" />
                    <circle cx="440" cy="90" r="40" fill="#fbbf24" />
                    <path d="M0 360L200 100L400 360Z" fill="#14b8a6" />
                    <path d="M200 360L420 180L600 360Z" fill="#0f766e" />
                  </svg>
                ) : (
                  <div className="rounded-lg bg-slate-950 p-6 text-sm leading-7 text-slate-300">
                    <h3 className="mb-4 font-semibold">PhoneNAS · DEMO</h3>
                    <p>
                      {t(
                        'Bienvenue dans votre espace de fichiers. Ce document est un exemple synthétique et ne contient aucune donnée privée.',
                        'Welcome to your file workspace. This is a synthetic document with no private data.',
                      )}
                    </p>
                  </div>
                )}
                <button
                  className={`${btn} mt-4 flex items-center gap-2`}
                  onClick={() => download(active)}
                >
                  <ArrowDownToLine size={15} />
                  {t('Télécharger cet exemple', 'Download sample')}
                </button>
              </>
            )}
            {dialog.action === 'share' && (
              <div className="space-y-4">
                <p className="break-all text-sm text-slate-400">{active?.name}</p>
                <label className="block text-sm">
                  {t('Expiration', 'Expiry')}
                  <select
                    className={`${input} mt-2`}
                    value={expires}
                    onChange={(e) => setExpires(e.target.value)}
                  >
                    {['1 h', '24 h', '7 j'].map((value) => (
                      <option key={value}>{value}</option>
                    ))}
                  </select>
                </label>
                <p className="rounded-lg bg-slate-950 p-3 text-sm">
                  {t('Permission : lecture seule', 'Permission: read only')}
                </p>
                <p className="text-xs text-amber-200">
                  {t(
                    'Partage fictif uniquement. Aucun lien public, mot de passe ou e-mail réel.',
                    'Synthetic sharing only. No real public link, password or email.',
                  )}
                </p>
                {active?.shared && (
                  <button
                    className={btn}
                    onClick={() => {
                      update(dialog.ids, { shared: false })
                      setDialog(null)
                      onEvent(t('Partage fictif révoqué', 'Synthetic share revoked'))
                    }}
                  >
                    {t('Révoquer le partage', 'Revoke share')}
                  </button>
                )}
              </div>
            )}
            {['rename', 'new'].includes(dialog.action) && (
              <label className="block text-sm">
                {t('Nom', 'Name')}
                <input
                  className={`${input} mt-2`}
                  value={name}
                  maxLength={100}
                  onChange={(e) => setName(e.target.value)}
                  autoComplete="off"
                />
                {validationError && (
                  <span className="mt-2 block text-xs text-amber-200">
                    {t(
                      'Nom unique, non vide, sans séparateur (100 caractères max).',
                      'Use a unique non-empty name without separators (100 characters max).',
                    )}
                  </span>
                )}
              </label>
            )}
            {dialog.action === 'move' && (
              <label className="block text-sm">
                {t('Dossier de destination', 'Destination folder')}
                <select
                  className={`${input} mt-2`}
                  value={target}
                  onChange={(e) => setTarget(Number(e.target.value))}
                >
                  <option value={0}>{t('Mon stockage', 'My storage')}</option>
                  {items
                    .filter(
                      (item) =>
                        item.kind === 'folder' &&
                        !item.trashed &&
                        !dialog.ids.some((id) => inside(item.id, id)),
                    )
                    .map((item) => (
                      <option key={item.id} value={item.id}>
                        {item.name}
                      </option>
                    ))}
                </select>
                {moveError && (
                  <span className="mt-2 block text-xs text-amber-200">
                    {t(
                      'Destination invalide ou nom déjà présent.',
                      'Invalid destination or duplicate name.',
                    )}
                  </span>
                )}
              </label>
            )}
            {dialog.action === 'delete' && (
              <p className="text-sm text-rose-200">
                {t(
                  'Supprimer définitivement ces exemples de la mémoire de démonstration ? Cette action ne touche aucun fichier réel.',
                  'Permanently remove these examples from demo memory? No actual file is affected.',
                )}
              </p>
            )}
            {dialog.action !== 'preview' && (
              <div className="mt-6 flex justify-end gap-2">
                <button className={btn} onClick={() => setDialog(null)}>
                  {t('Annuler', 'Cancel')}
                </button>
                <button
                  className="rounded-lg bg-teal-400 px-4 py-2 text-sm font-medium text-slate-950 disabled:opacity-40"
                  disabled={!!validationError || !!moveError}
                  onClick={submit}
                >
                  {dialog.action === 'share'
                    ? t('Enregistrer le partage fictif', 'Save synthetic share')
                    : t('Confirmer', 'Confirm')}
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </section>
  )
}
