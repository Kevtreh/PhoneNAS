import { useTranslation } from 'react-i18next'

export default function Dashboard() {
  const { t } = useTranslation()
  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-4 p-6">
      <h1 className="text-3xl font-bold tracking-tight">PhoneNAS</h1>
      <p className="text-neutral-400">{t('dashboard.placeholder')}</p>
    </main>
  )
}
