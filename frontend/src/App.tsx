import { Navigate, Route, Routes } from 'react-router-dom'

import Dashboard from './pages/Dashboard'
import SharedFile from './pages/SharedFile'

/**
 * Squelette Phase 0 : une seule route placeholder.
 * Les pages métier (Monitoring, Services, Alertes, Fichiers…) arrivent en Phases 1–3.
 */
export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/dashboard" replace />} />
      <Route path="/dashboard" element={<Dashboard />} />
      <Route path="/monitoring" element={<Dashboard />} />
      <Route path="/shared" element={<SharedFile />} />
    </Routes>
  )
}
