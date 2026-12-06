import PermissionButton from '../access/PermissionButton'
import Overlay from '../components/Overlay'
import { Folder, Image, FileText, Star, MoreHorizontal, Trash2 } from 'lucide-react'
import type { Item } from './data'
import type { FileModel } from './useFileWorkspace'
import { btn } from './styles'
export default function FileCard({ item, model }: { item: Item; model: FileModel }) {
  const {
    t,
    displayName,
    english,
    items,
    place,
    grid,
    selected,
    setSelected,
    menu,
    setMenu,
    changePlace,
    open,
    update,
    trash,
    restore,
    download,
  } = model
  const Icon = item.kind === 'folder' ? Folder : item.kind === 'image' ? Image : FileText
  return (
    <article
      key={item.id}
      aria-label={displayName(item)}
      className={`relative min-w-0 rounded-xl border p-3 ${selected.includes(item.id) ? 'border-teal-500 bg-teal-950/20' : 'border-slate-800 bg-slate-900'} ${grid ? '' : 'flex flex-wrap items-center gap-3'}`}
    >
      <div className={`flex items-center justify-between ${grid ? 'mb-3' : ''}`}>
        <label className="flex min-h-11 min-w-11 items-center justify-center">
          <input
            type="checkbox"
            aria-label={`${t('Sélectionner', 'Select')} ${displayName(item)}`}
            checked={selected.includes(item.id)}
            onChange={(e) =>
              setSelected((ids) =>
                e.target.checked ? [...ids, item.id] : ids.filter((id) => id !== item.id),
              )
            }
          />
        </label>
        {grid && (
          <PermissionButton
            action="files.write"
            aria-label={`${t('Favori', 'Favorite')} ${displayName(item)}`}
            className={
              item.favorite
                ? 'flex min-h-11 min-w-11 items-center justify-center text-amber-300'
                : 'flex min-h-11 min-w-11 items-center justify-center text-slate-600'
            }
            onClick={() => update([item.id], { favorite: !item.favorite })}
          >
            <Star size={15} fill={item.favorite ? 'currentColor' : 'none'} />
          </PermissionButton>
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
          <p className="truncate text-sm font-medium">{displayName(item)}</p>
          <p className="mt-1 text-xs text-slate-500">
            {item.kind === 'folder'
              ? `${items.filter((child) => child.parent === item.id && !child.trashed).length} ${t('éléments', 'items')}`
              : `${(item.bytes / 1024).toFixed(1)} ${t('Ko', 'KB')}`}{' '}
            · {item.shared ? t('Partagé · ', 'Shared · ') : ''}
            {new Intl.DateTimeFormat(english ? 'en' : 'fr', {
              month: 'short',
              day: 'numeric',
            }).format(new Date(2026, 11, item.day))}
          </p>
        </div>
      </button>
      <div
        className={`mt-3 flex flex-wrap gap-2 ${grid ? 'justify-end' : 'ml-auto w-full justify-end sm:w-auto'}`}
      >
        {place === 'trash' ? (
          <PermissionButton action="files.write" className={btn} onClick={() => restore([item.id])}>
            {t('Restaurer', 'Restore')}
          </PermissionButton>
        ) : (
          <>
            <PermissionButton
              action="files.write"
              aria-label={`${t('Partager', 'Share')} ${displayName(item)}`}
              className={btn}
              onClick={() => open('share', [item.id])}
            >
              {t('Partager', 'Share')}
            </PermissionButton>
            <button
              aria-label={`${t('Actions pour', 'Actions for')} ${displayName(item)}`}
              aria-expanded={menu === item.id}
              aria-haspopup="dialog"
              className={btn}
              onClick={() => setMenu(menu === item.id ? null : item.id)}
            >
              <MoreHorizontal size={16} />
            </button>
          </>
        )}
      </div>
      {menu === item.id && (
        <Overlay
          title={`${t('Actions pour', 'Actions for')} ${displayName(item)}`}
          titleId={`file-actions-${item.id}`}
          closeLabel={t('Fermer les actions', 'Close actions')}
          onClose={() => setMenu(null)}
        >
          {item.kind !== 'folder' && (
            <button
              className="block min-h-12 w-full rounded p-3 text-left text-sm hover:bg-slate-800"
              onClick={() => {
                download(item)
                setMenu(null)
              }}
            >
              {t('Télécharger', 'Download')}
            </button>
          )}
          {(['rename', 'move'] as const).map((action) => (
            <PermissionButton
              action="files.write"
              key={action}
              className="block min-h-12 w-full rounded p-3 text-left text-sm hover:bg-slate-800"
              onClick={() => open(action, [item.id])}
            >
              {action === 'rename' ? t('Renommer', 'Rename') : t('Déplacer', 'Move')}
            </PermissionButton>
          ))}
          <PermissionButton
            action="files.write"
            className="block min-h-12 w-full rounded p-3 text-left text-sm hover:bg-slate-800"
            onClick={() => {
              update([item.id], { favorite: !item.favorite })
              setMenu(null)
            }}
          >
            {t('Basculer favori', 'Toggle favorite')}
          </PermissionButton>
          <PermissionButton
            action="files.write"
            className="flex min-h-12 w-full items-center gap-2 rounded p-3 text-left text-sm text-rose-300 hover:bg-slate-800"
            onClick={() => trash([item.id])}
          >
            <Trash2 size={13} />
            {t('Corbeille', 'Trash')}
          </PermissionButton>
        </Overlay>
      )}
    </article>
  )
}
