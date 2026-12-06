import RecoveryPanel from './RecoveryPanel'
import MediaPanel from './MediaPanel'
import PermissionButton from '../access/PermissionButton'
import { ChevronRight, Folder, Grid2X2, HardDrive, List, Search, Upload, X } from 'lucide-react'
import FileCard from './FileCard'
import FileDialog from './FileDialog'
import { useFileWorkspace } from './useFileWorkspace'
import { btn, input } from './styles'
export default function FileWorkspace({
  english,
  onEvent,
}: {
  english: boolean
  onEvent: (message: string) => void
}) {
  const model = useFileWorkspace(english, onEvent)
  const {
    t,
    displayName,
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
    transfers,
    setTransfers,
    nextId,
    byId,
    changePlace,
    open,
    trash,
    restore,
    visible,
    breadcrumbs,
    navigation,
  } = model

  return (
    <section
      aria-label={t('Explorateur de fichiers', 'File explorer')}
      className="overflow-hidden rounded-2xl border border-slate-800 bg-slate-900/60"
    >
      <div className="flex flex-col lg:flex-row">
        <aside className="border-b border-slate-800 p-3 lg:w-44 xl:w-48 lg:shrink-0 lg:border-b-0 lg:border-r">
          <p className="mb-3 text-xs uppercase tracking-widest text-slate-500">PhoneNAS Drive</p>
          <label className="block text-xs text-slate-400 lg:hidden">
            {t('Emplacement', 'Location')}
            <select
              aria-label={t('Choisir un emplacement', 'Choose a location')}
              className={`${input} mt-2`}
              value={place}
              onChange={(event) => changePlace(event.target.value as typeof place)}
            >
              {navigation.map(([key, label]) => (
                <option key={key} value={key}>
                  {label}
                </option>
              ))}
            </select>
          </label>
          <nav
            aria-label={t('Emplacements', 'Locations')}
            className="hidden flex-col gap-1 lg:flex"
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
          <div className="mt-6 hidden border-t border-slate-800 pt-4 text-xs text-slate-500 lg:block">
            <HardDrive size={18} className="mb-2 text-teal-400" />
            {t('Stockage simulé', 'Simulated storage')}
            <p className="mt-2">{t('84 / 128 Go · USB 32 Go', '84 / 128 GB · USB 32 GB')}</p>
            <p className="mt-3 text-amber-200/80">
              {t(
                'En mémoire uniquement. Aucun fichier personnel importé.',
                'In memory only. No personal files imported.',
              )}
            </p>
          </div>
        </aside>
        <div className="min-w-0 flex-1 p-3 sm:p-4 xl:p-6">
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
            <div className="flex min-w-0 flex-wrap items-center gap-1 text-sm [&_button]:max-w-48 [&_button]:truncate">
              <button
                className="text-slate-400 hover:text-teal-300"
                onClick={() => changePlace('files')}
              >
                {t('Mon stockage', 'My storage')}
              </button>
              {place === 'files' ? (
                breadcrumbs.map((item) => (
                  <span key={item.id} className="flex min-h-11 items-center gap-2">
                    <ChevronRight size={14} />
                    <button onClick={() => changePlace('files', item.id)}>
                      {displayName(item)}
                    </button>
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
                <PermissionButton
                  action="files.write"
                  className="flex items-center gap-2 rounded-lg bg-teal-400 px-3 py-2 text-xs font-semibold text-slate-950 hover:bg-teal-300"
                  onClick={() => {
                    const id = nextId.current++
                    setItems((rows) => [
                      ...rows,
                      {
                        id,
                        parent: folder,
                        name: `Exemple-${id}.txt`,
                        nameEn: `Sample-${id}.txt`,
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
                </PermissionButton>
                <PermissionButton
                  action="files.write"
                  className={btn}
                  onClick={() => open('new', [])}
                >
                  {t('Nouveau dossier', 'New folder')}
                </PermissionButton>
              </>
            )}
            <label className="relative order-first w-full min-w-0 sm:order-none sm:min-w-40 sm:flex-1">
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
              className={`${input} flex-1 sm:w-auto sm:flex-none`}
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
              <option value="pdf">PDF</option>
            </select>
            <select
              aria-label={t('Trier', 'Sort')}
              className={`${input} flex-1 sm:w-auto sm:flex-none`}
              value={sort}
              onChange={(e) => setSort(e.target.value)}
            >
              <option value="name">{t('Nom A–Z', 'Name A–Z')}</option>
              <option value="date">{t('Plus récents', 'Newest')}</option>
              <option value="size">{t('Taille', 'Size')}</option>
            </select>
          </div>
          <div className="mb-4 flex flex-wrap items-center gap-2 rounded-lg bg-slate-950/60 p-3 text-xs">
            <label className="flex min-h-11 items-center gap-2">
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
                  <PermissionButton
                    action="files.write"
                    className={btn}
                    onClick={() => restore(selected)}
                  >
                    {t('Restaurer', 'Restore')}
                  </PermissionButton>
                  <PermissionButton
                    action="files.write"
                    className={btn}
                    onClick={() => open('delete', selected)}
                  >
                    {t('Supprimer définitivement', 'Delete permanently')}
                  </PermissionButton>
                </>
              ) : (
                <>
                  <PermissionButton
                    action="files.write"
                    className={btn}
                    onClick={() => open('move', selected)}
                  >
                    {t('Déplacer', 'Move')}
                  </PermissionButton>
                  <PermissionButton
                    action="files.write"
                    className={btn}
                    onClick={() => trash(selected)}
                  >
                    {t('Corbeille', 'Trash')}
                  </PermissionButton>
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
            {visible.map((item) => (
              <FileCard key={item.id} item={item} model={model} />
            ))}
          </div>
          <RecoveryPanel model={model} />
          <MediaPanel english={english} />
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
                    {byId(row.id) ? displayName(byId(row.id)!) : t('Exemple', 'Sample')} ·{' '}
                    {row.progress}%
                  </p>
                  <p aria-live="polite">
                    {row.state === 'failed'
                      ? t('Interrompu : échec simulé', 'Interrupted: simulated failure')
                      : row.state === 'paused'
                        ? t('En pause', 'Paused')
                        : row.progress >= 100
                          ? t('Terminé', 'Completed')
                          : t('En cours', 'Running')}
                  </p>
                  {row.progress < 100 && (
                    <div className="flex flex-wrap gap-2">
                      <PermissionButton
                        action="files.write"
                        className={btn}
                        onClick={() =>
                          setTransfers((rows) =>
                            rows.map((r) =>
                              r.id === row.id
                                ? {
                                    ...r,
                                    state:
                                      r.state === 'paused' || r.state === 'failed'
                                        ? 'running'
                                        : 'paused',
                                  }
                                : r,
                            ),
                          )
                        }
                      >
                        {row.state === 'paused' || row.state === 'failed'
                          ? t('Reprendre le transfert', 'Resume transfer')
                          : t('Suspendre le transfert', 'Pause transfer')}
                      </PermissionButton>
                      <PermissionButton
                        action="files.write"
                        className={btn}
                        disabled={row.state === 'failed'}
                        onClick={() =>
                          setTransfers((rows) =>
                            rows.map((r) => (r.id === row.id ? { ...r, state: 'failed' } : r)),
                          )
                        }
                      >
                        {t('Simuler une interruption', 'Simulate interruption')}
                      </PermissionButton>
                    </div>
                  )}
                  <progress
                    aria-label={`${t('Transfert', 'Transfer')} ${row.id}`}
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
      <FileDialog model={model} onEvent={onEvent} />
    </section>
  )
}
