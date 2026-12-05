import { useEffect, useState } from 'react'
import {
  Activity,
  Bell,
  Folder,
  HardDrive,
  LayoutDashboard,
  Menu,
  Network,
  Settings,
  SlidersHorizontal,
  Shield,
  Smartphone,
} from 'lucide-react'
import type { DemoState } from '../hooks/useDemoState'
import { sections, type Section } from '../navigation'
import Overlay from './Overlay'

const icons = [
  LayoutDashboard,
  Activity,
  Settings,
  Folder,
  Bell,
  Shield,
  Network,
  HardDrive,
  SlidersHorizontal,
]
export default function Sidebar({ model }: { model: DemoState }) {
  const { section, setSection, setNotice, labels, t } = model
  const [open, setOpen] = useState(false)
  useEffect(() => {
    const media = window.matchMedia?.('(min-width: 1024px)')
    if (!media) return
    const update = () => {
      if (media.matches) setOpen(false)
    }
    media.addEventListener('change', update)
    return () => media.removeEventListener('change', update)
  }, [])
  const choose = (name: Section) => {
    setSection(name)
    setNotice('')
    setOpen(false)
  }
  const links = (
    <nav aria-label={t('Navigation principale', 'Main navigation')} className="flex flex-col gap-1">
      {sections.map((name, i) => {
        const Icon = icons[i]
        return (
          <button
            key={name}
            aria-current={section === name ? 'page' : undefined}
            onClick={() => choose(name)}
            className={`flex min-h-12 items-center gap-3 rounded-xl px-3 py-3 text-left text-sm ${section === name ? 'bg-teal-400/10 text-teal-300' : 'text-slate-400 hover:bg-slate-800 hover:text-white'}`}
          >
            <Icon className="shrink-0" size={18} />
            {labels[i]}
          </button>
        )
      })}
    </nav>
  )
  return (
    <>
      <div className="sticky top-0 z-30 flex items-center justify-between gap-3 border-b border-slate-800 bg-slate-950/95 px-4 py-2 lg:hidden">
        <span className="flex items-center gap-2 font-semibold">
          <Smartphone size={21} className="text-teal-300" />
          PhoneNAS <span className="text-[10px] text-teal-400">DEMO</span>
        </span>
        <button
          className="flex min-h-11 items-center gap-2 rounded-lg border border-slate-700 px-3 text-sm"
          aria-expanded={open}
          aria-haspopup="dialog"
          onClick={() => setOpen(true)}
        >
          <Menu size={20} />
          {t('Menu', 'Menu')}
        </button>
      </div>
      <aside className="hidden w-56 shrink-0 self-start border-r border-slate-800 p-5 lg:sticky lg:top-0 lg:block lg:h-screen lg:overflow-y-auto xl:w-60">
        <a href="/" className="mb-8 flex items-center gap-2 text-xl font-bold">
          <Smartphone className="text-teal-300" />
          PhoneNAS<span className="text-xs font-normal text-teal-400">DEMO</span>
        </a>
        <p className="mb-3 text-xs uppercase tracking-widest text-slate-500">
          {t('Espace de gestion', 'Workspace')}
        </p>
        {links}
        <div className="mt-8 rounded-xl border border-slate-800 p-4 text-xs text-slate-400">
          Pixel · {t('simulé', 'simulated')}
          <p className="mt-2">{t('Aucune connexion réelle', 'No live connection')}</p>
        </div>
      </aside>
      {open && (
        <Overlay
          title={t('Navigation', 'Navigation')}
          closeLabel={t('Fermer le menu', 'Close menu')}
          titleId="navigation-title"
          drawer
          onClose={() => setOpen(false)}
        >
          {links}
          <p className="mt-6 text-xs text-amber-200">
            {t('Données fictives. Ne saisir aucun secret.', 'Synthetic data. Never enter secrets.')}
          </p>
        </Overlay>
      )}
    </>
  )
}
