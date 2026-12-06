import SectionBoundary from './components/SectionBoundary'
import CapabilitiesPanel from './components/CapabilitiesPanel'
import { useEffect, useRef } from 'react'
import AccessProvider from './access/AccessProvider'
import RolePanel from './access/RolePanel'
import MonitoringPage from './pages/MonitoringPage'
import SettingsPage from './pages/SettingsPage'
import PwaPanel from './components/PwaPanel'
import Sidebar from './components/Sidebar'
import { useDemoState } from './hooks/useDemoState'
import { sections } from './navigation'
import OverviewPage from './pages/OverviewPage'
import ServicesPage from './pages/ServicesPage'
import FilesPage from './pages/FilesPage'
import AlertsPage from './pages/AlertsPage'
import SecurityPage from './pages/SecurityPage'
import NetworkPage from './pages/NetworkPage'
import MaintenancePage from './pages/MaintenancePage'
export default function Demo() {
  return (
    <AccessProvider>
      <DemoContent />
    </AccessProvider>
  )
}
function DemoContent() {
  const model = useDemoState()
  const { section, english, setEnglish, notice, setNotice, online, t, labels, button } = model
  const previousSection = useRef(section)
  useEffect(() => {
    if (previousSection.current === section) return
    previousSection.current = section
    const target =
      section === 'Réseau' && window.location.hash === '#demo-reports'
        ? 'demo-reports'
        : 'demo-page-title'
    document.getElementById(target)?.focus()
  }, [section])
  return (
    <div className="demo-app min-h-screen bg-[#090e19] text-slate-200">
      <a
        href="#demo-content"
        onClick={() => document.getElementById('demo-content')?.focus()}
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-teal-300 focus:p-3 focus:text-slate-950"
      >
        {t('Aller au contenu', 'Skip to content')}
      </a>
      <div className="border-b border-amber-700/40 bg-amber-950/40 px-5 py-2 text-center text-xs text-amber-200">
        {t(
          'DÉMONSTRATION · Données fictives · Aucune action sur votre téléphone ou routeur · Ne saisir aucun secret',
          'DEMO · Synthetic data · No phone or router connected · Never enter secrets',
        )}
      </div>
      <div className="mx-auto flex max-w-[1600px] flex-col lg:flex-row">
        <Sidebar model={model} />
        <main
          id="demo-content"
          tabIndex={-1}
          className="min-w-0 flex-1 space-y-4 p-3 pb-8 sm:space-y-6 sm:p-5 xl:p-8"
        >
          <header className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="mb-1 text-xs text-slate-500">
                PhoneNAS / {labels[sections.indexOf(section)]}
              </p>
              <h1
                id="demo-page-title"
                tabIndex={-1}
                className="text-2xl font-semibold tracking-tight md:text-3xl"
              >
                {labels[sections.indexOf(section)]}
              </h1>
            </div>
            <div className="flex items-center gap-3">
              <span className="text-xs text-slate-400">
                {online ? t('Démo locale active', 'Local demo active') : t('Hors ligne', 'Offline')}
              </span>
              <button
                className={button}
                onClick={() => setEnglish(!english)}
                aria-label="Change language"
              >
                {english ? 'FR' : 'EN'}
              </button>
              <span className="rounded-full bg-slate-800 px-3 py-2 text-xs">AD · Demo</span>
            </div>
          </header>
          <RolePanel english={english} />
          <CapabilitiesPanel english={english} />
          {model.maintenance && (
            <div
              role="status"
              className="rounded-xl border border-amber-600 bg-amber-950/50 p-4 text-sm text-amber-200"
            >
              <strong>{t('Maintenance simulée active', 'Simulated maintenance active')}</strong>
              <p className="mt-2">
                {t(
                  'Actions des services, sauvegardes, optimisation, tâches et nettoyage simulés bloqués. Consultation, aperçu et export restent disponibles. Ce mode ne protège aucun système réel.',
                  'Simulated service actions, backups, optimization, tasks and cleanup are blocked. Viewing, preview and export remain available. This mode protects no actual system.',
                )}
              </p>
              <button
                className={`${button} mt-3`}
                disabled={!model.access.can('maintenance.execute')}
                onClick={() => model.setMaintenance(false)}
              >
                {t('Quitter la maintenance simulée', 'Exit simulated maintenance')}
              </button>
            </div>
          )}
          {notice && (
            <div
              role="status"
              className="flex items-center justify-between rounded-xl border border-teal-700 bg-teal-950/40 p-4 text-sm text-teal-200"
            >
              {notice}
              <button aria-label={t('Fermer', 'Close')} onClick={() => setNotice('')}>
                ✕
              </button>
            </div>
          )}
          <SectionBoundary english={english} active={section === 'Vue d’ensemble'}>
            <OverviewPage model={model} />
          </SectionBoundary>
          <SectionBoundary english={english} active={section === 'Monitoring'}>
            <MonitoringPage model={model} />
          </SectionBoundary>
          <SectionBoundary english={english} active={section === 'Services'}>
            <ServicesPage model={model} />
          </SectionBoundary>
          <SectionBoundary english={english} active={section === 'Fichiers'}>
            <FilesPage model={model} />
          </SectionBoundary>
          <SectionBoundary english={english} active={section === 'Alertes'}>
            <AlertsPage model={model} />
          </SectionBoundary>
          <SectionBoundary english={english} active={section === 'Sécurité'}>
            <SecurityPage model={model} />
          </SectionBoundary>
          <SectionBoundary english={english} active={section === 'Réseau'}>
            <NetworkPage model={model} />
          </SectionBoundary>
          <SectionBoundary english={english} active={section === 'Maintenance'}>
            <MaintenancePage model={model} />
          </SectionBoundary>
          <SectionBoundary english={english} active={section === 'Paramètres'}>
            <SettingsPage model={model} />
          </SectionBoundary>
          <PwaPanel english={english} />
          <footer className="border-t border-slate-800 pt-5 text-xs text-slate-500">
            PhoneNAS ·{' '}
            {t(
              'Démo interactive isolée — pas une instance de production',
              'Isolated interactive demo — not a production instance',
            )}{' '}
            · v0.2-demo
          </footer>
        </main>
      </div>
    </div>
  )
}
