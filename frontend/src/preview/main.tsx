import { createRoot } from 'react-dom/client'
import Demo from './Demo'
import '../index.css'
import './demo.css'

const root = document.getElementById('root')
if (!root) throw new Error('Racine absente')
createRoot(root).render(<Demo />)
