import { useEffect, useState } from 'react'
export default function MediaPanel({ english }: { english: boolean }) {
  const t = (fr: string, en: string) => (english ? en : fr)
  const [kind, setKind] = useState('video')
  const [playing, setPlaying] = useState(false)
  const [second, setSecond] = useState(0)
  useEffect(() => {
    if (!playing || second >= 10) return
    const timer = window.setTimeout(() => setSecond((n) => n + 1), 1000)
    return () => window.clearTimeout(timer)
  }, [playing, second])
  return (
    <details className="my-4 rounded-xl border border-slate-700 p-4">
      <summary>{t('Aperçus audio / vidéo fictifs', 'Synthetic audio / video previews')}</summary>
      <p className="my-3 text-sm text-slate-400">
        {t(
          'Maquette de lecteur de 10 secondes, sans piste, son, décodage ni requête. Aucun fichier personnel ouvert. La vidéo affiche un dessin, l’audio une forme d’onde illustrative.',
          'Ten-second player mockup with no track, sound, decoding or request. No personal file opened. Video shows a drawing, audio an illustrative waveform.',
        )}
      </p>
      <label>
        {t('Type d’aperçu fictif', 'Synthetic preview type')}
        <select
          className="ml-3 rounded border border-slate-700 bg-slate-950 p-2"
          value={kind}
          onChange={(e) => {
            setKind(e.target.value)
            setPlaying(false)
            setSecond(0)
          }}
        >
          <option value="video">{t('Vidéo fictive', 'Synthetic video')}</option>
          <option value="audio">
            {t('Audio fictif (silencieux)', 'Synthetic audio (silent)')}
          </option>
        </select>
      </label>
      <svg
        viewBox="0 0 300 70"
        className="my-3 h-24 w-full"
        role="img"
        aria-label={t(
          'Illustration média sans piste réelle',
          'Media illustration without actual track',
        )}
      >
        <rect width="300" height="70" fill="#0f172a" />
        {kind === 'video' ? (
          <circle cx={20 + second * 25} cy={35} r={15} fill="#2dd4bf" />
        ) : (
          Array.from({ length: 20 }, (_, i) => (
            <rect
              key={i}
              x={i * 15}
              y={15 + (i % 3) * 5}
              width={8}
              height={40 - (i % 3) * 10}
              fill="#2dd4bf"
            />
          ))
        )}
      </svg>
      <label className="block">
        {t('Position fictive (secondes)', 'Synthetic position (seconds)')}
        <input
          type="range"
          min={0}
          max={10}
          step={1}
          value={second}
          onChange={(e) => setSecond(+e.target.value)}
        />
      </label>
      <p aria-live="off">
        {second} / 10 s ·{' '}
        {second >= 10
          ? t('Terminé', 'Finished')
          : playing
            ? t('Lecture simulée', 'Simulated playback')
            : t('En pause', 'Paused')}
      </p>
      <button
        className="min-h-11 rounded border border-slate-700 px-3"
        onClick={() => {
          if (second >= 10) setSecond(0)
          setPlaying((p) => !p || second >= 10)
        }}
      >
        {playing && second < 10
          ? t('Pause média fictif', 'Pause synthetic media')
          : t('Lire média fictif', 'Play synthetic media')}
      </button>
    </details>
  )
}
