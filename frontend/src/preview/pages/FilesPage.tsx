import type { DemoState } from '../hooks/useDemoState'
import FileWorkspace from '../files/FileWorkspace'
export default function FilesPage({ model }: { model: DemoState }) {
  const { section, english, act } = model
  return (
    <>
      <div hidden={section !== 'Fichiers'}>
        <FileWorkspace english={english} onEvent={act} />
      </div>
    </>
  )
}
