import { createRoot } from 'react-dom/client'
import NasPanel from '../components/NasPanel'
import '../index.css'
import { installPreviewTransport } from './transport'

installPreviewTransport()
const root = document.getElementById('root')
if (!root) throw new Error('Racine absente')
createRoot(root).render(
  <main className="mx-auto max-w-5xl space-y-6 p-6">
    <header className="rounded-xl border border-amber-500 p-6">
      <h1 className="text-3xl font-bold">PhoneNAS — prévisualisation isolée</h1>
      <p>
        DONNÉES FICTIVES — lecture seule. Aucun compte, serveur NAS, fichier privé, Supabase ou
        réseau local n’est connecté.
      </p>
      <p>
        Cette version sert à vérifier l’interface sur un hébergement statique, pas à accéder au
        téléphone. Ne saisir aucun secret.
      </p>
    </header>
    <NasPanel token="synthetic-preview-not-a-credential" />
  </main>,
)
