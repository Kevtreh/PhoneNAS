import { useState } from 'react'
import { useProtectedState } from '../access/useProtectedState'
import PermissionButton from '../access/PermissionButton'
import Overlay from '../components/Overlay'
import type { DemoState } from '../hooks/useDemoState'
const initialLogs = Array.from({ length: 24 }, (_, i) => ({ id: i + 1, age: i * 4, kb: 12 + i }))
export default function AdvancedPanel({ model }: { model: DemoState }) {
  const { t, card, button } = model
  const [days, setDays] = useState('30')
  const [logs, setLogs] = useProtectedState('maintenance.execute', initialLogs)
  const [report, setReport] = useProtectedState<
    { kind: 'purge'; count: number; kb: number } | { kind: 'optimization' } | null
  >('maintenance.execute', null)
  const [confirm, setConfirm] = useState(false)
  const [optimize, setOptimize] = useState(false)
  const [cpu, setCpu] = useState('70')
  const [interval, setInterval] = useState('10')
  const [profile, setProfile] = useProtectedState<{ cpu: number; interval: number } | null>(
    'maintenance.configure',
    null,
  )
  const valid = /^\d+$/.test(days) && Number(days) >= 1 && Number(days) <= 90
  const candidates = valid ? logs.filter((row) => row.age > Number(days)) : []
  const kb = candidates.reduce((sum, row) => sum + row.kb, 0)
  const validProfile =
    /^\d+$/.test(cpu) &&
    +cpu >= 10 &&
    +cpu <= 100 &&
    /^\d+$/.test(interval) &&
    [5, 10, 30, 60].includes(+interval)
  return (
    <section className={`${card} space-y-4`}>
      <h2>
        {t(
          'Rétention, optimisation et profil personnalisé mock',
          'Mock retention, optimization and custom profile',
        )}
      </h2>
      <p className="text-sm text-slate-400">
        {t(
          'Inventaire de 24 journaux synthétiques, aucun journal OS. Prévisualisation avant purge. L’optimisation calcule un rapport fictif sans toucher SQLite. Profil : plafond de la carte CPU et intervalle du timer local, aucune politique Android appliquée.',
          'Inventory of 24 synthetic logs, no OS logs. Preview before purge. Optimization computes a synthetic report without touching SQLite. Profile: CPU card cap and local timer interval, no Android policy applied.',
        )}
      </p>
      <label className="block">
        {t('Conserver les logs (jours)', 'Keep logs (days)')}
        <input
          className="ml-3 rounded border border-slate-700 bg-slate-950 p-2"
          type="number"
          min={1}
          max={90}
          value={days}
          onChange={(e) => setDays(e.target.value)}
        />
      </label>
      <p aria-live="polite">
        {logs.length}{' '}
        {t('journaux restants ; prévisualisation purge', 'remaining logs; purge preview')} :{' '}
        {candidates.length} / {kb} Ko
      </p>
      <PermissionButton
        action="maintenance.execute"
        className={button}
        disabled={!valid || !candidates.length || model.maintenance}
        onClick={() => setConfirm(true)}
      >
        {t('Préparer la purge des logs', 'Prepare log purge')}
      </PermissionButton>
      <PermissionButton
        action="maintenance.execute"
        className={button}
        disabled={model.maintenance}
        id="optimization-preview"
        onClick={() => setOptimize(true)}
      >
        {t('Analyser et optimiser fictivement', 'Analyze and optimize synthetically')}
      </PermissionButton>
      <p role="status">
        {report?.kind === 'purge'
          ? `${t('Purge fictive terminée', 'Synthetic purge completed')} : ${report.count} / ${report.kb} ${t('Ko', 'KB')}`
          : report?.kind === 'optimization'
            ? t(
                'Rapport mock : intégrité OK ; pages avant 1024, après 960 ; gain fictif 256 Ko ; zéro écriture SQLite réelle.',
                'Mock report: integrity OK; pages before 1024, after 960; synthetic saving 256 KB; zero actual SQLite writes.',
              )
            : ''}
      </p>
      <fieldset className="grid gap-3 sm:grid-cols-2">
        <legend>{t('Profil personnalisé', 'Custom profile')}</legend>
        <label>
          {t('Budget CPU (%)', 'CPU budget (%)')}
          <input
            className="ml-2 rounded border border-slate-700 bg-slate-950 p-2"
            type="number"
            min={10}
            max={100}
            value={cpu}
            onChange={(e) => setCpu(e.target.value)}
          />
        </label>
        <label>
          {t('Intervalle conseillé (s)', 'Recommended interval (s)')} (5 / 10 / 30 / 60)
          <input
            className="ml-2 rounded border border-slate-700 bg-slate-950 p-2"
            type="number"
            min={5}
            max={60}
            value={interval}
            onChange={(e) => setInterval(e.target.value)}
          />
        </label>
        <PermissionButton
          action="maintenance.configure"
          className={button}
          disabled={!validProfile || model.maintenance}
          onClick={() => {
            if (
              !model.access.require('maintenance.configure') ||
              model.maintenance ||
              !validProfile
            )
              return
            setProfile({ cpu: +cpu, interval: +interval })
            model.setCpuBudget(+cpu)
            model.applyConfig({ ...model.config, intervalSeconds: +interval as 5 | 10 | 30 | 60 })
            model.setProfile('Personnalisé')
          }}
        >
          {t('Appliquer le profil mock personnalisé', 'Apply custom mock profile')}
        </PermissionButton>
      </fieldset>
      {profile && (
        <p>
          {t(
            'Profil mémorisé (effet sur synthèse et timer local)',
            'Saved profile (affects overview and local timer)',
          )}{' '}
          : CPU ≤ {profile.cpu}% · {profile.interval} s
        </p>
      )}
      {optimize && (
        <Overlay
          title={t('Prévisualisation optimisation mock', 'Mock optimization preview')}
          titleId="optimization-title"
          closeLabel={t('Fermer la fenêtre', 'Close dialog')}
          onClose={() => setOptimize(false)}
        >
          <p>
            {t(
              'Scénario : intégrité OK, 1024 pages de 4 Ko ; 64 pages récupérables (256 Ko). Aucune opération SQLite exécutée. Confirmez pour créer le rapport fictif.',
              'Scenario: integrity OK, 1024 pages of 4 KB; 64 reclaimable pages (256 KB). No SQLite operation executed. Confirm to create the synthetic report.',
            )}
          </p>
          <button className={button} onClick={() => setOptimize(false)}>
            {t('Annuler', 'Cancel')}
          </button>
          <PermissionButton
            action="maintenance.execute"
            className={button}
            disabled={model.maintenance}
            onClick={() =>
              model.runHeavy(() => {
                setReport({ kind: 'optimization' })
                setOptimize(false)
              })
            }
          >
            {t('Confirmer optimisation fictive', 'Confirm synthetic optimization')}
          </PermissionButton>
        </Overlay>
      )}
      {confirm && (
        <Overlay
          title={t('Confirmer la purge fictive ?', 'Confirm synthetic purge?')}
          titleId="purge-log-title"
          closeLabel={t('Fermer la fenêtre', 'Close dialog')}
          onClose={() => setConfirm(false)}
        >
          <p>
            {candidates.length}{' '}
            {t(
              'logs synthétiques seront retirés ; aucune suppression réelle.',
              'synthetic logs will be removed; no actual deletion.',
            )}
          </p>
          <button className={button} onClick={() => setConfirm(false)}>
            {t('Annuler', 'Cancel')}
          </button>
          <PermissionButton
            action="maintenance.execute"
            className={button}
            disabled={!valid || model.maintenance || !candidates.length}
            onClick={() =>
              model.runHeavy(() => {
                if (!valid || !candidates.length) return
                const ids = candidates.map((row) => row.id)
                setLogs((rows) => rows.filter((row) => !ids.includes(row.id)))
                setReport({ kind: 'purge', count: ids.length, kb })
                setConfirm(false)
              })
            }
          >
            {t('Confirmer la purge des logs', 'Confirm log purge')}
          </PermissionButton>
        </Overlay>
      )}
    </section>
  )
}
