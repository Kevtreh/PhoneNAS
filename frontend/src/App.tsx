import { Navigate, Route, Routes } from 'react-router-dom'

import Dashboard from './pages/Dashboard'
import SharedFile from './pages/SharedFile'

/** Connected interface: data and permissions come from the authenticated API only. */
export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/dashboard" replace />} />
      <Route path="/login" element={<Dashboard />} />
      <Route path="/dashboard" element={<Dashboard />} />
      <Route path="/monitoring" element={<Dashboard />} />
      <Route path="/shared" element={<SharedFile />} />
    </Routes>
  )
}
