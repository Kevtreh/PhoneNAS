import ts from 'typescript'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath, URL } from 'node:url'
const root = fileURLToPath(new URL('../src/preview', import.meta.url))
const pairs = new Map()
function walk(dir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, entry.name)
    if (entry.isDirectory()) walk(p)
    else if (/\.tsx?$/.test(p) && !p.endsWith('translations.ts')) {
      const ast = ts.createSourceFile(p, fs.readFileSync(p, 'utf8'), ts.ScriptTarget.Latest, true)
      function visit(n) {
        if (
          ts.isCallExpression(n) &&
          n.expression.getText(ast) === 't' &&
          n.arguments.length === 2 &&
          n.arguments.every(ts.isStringLiteral)
        ) {
          pairs.set(n.arguments[0].text, n.arguments[1].text)
        }
        ts.forEachChild(n, visit)
      }
      visit(ast)
    }
  }
}
walk(root)
for (const [fr, en] of [
  ['Température batterie élevée', 'Battery temperature high'],
  ['41,2 °C · seuil 40 °C · il y a 12 min', '41.2 °C · threshold 40 °C · 12 min ago'],
  ['Sauvegarde terminée', 'Backup completed'],
  ['Configuration + SQLite · il y a 2 h', 'Configuration + SQLite · 2 h ago'],
  ['Connexion à la démonstration', 'Signed in to demo'],
  ['Sauvegarde simulée vérifiée', 'Simulated backup verified'],
])
  pairs.set(fr, en)
fs.writeFileSync(
  path.join(root, 'translations.ts'),
  '/** Known synthetic messages, including historical in-memory events. No user text is translated. */\nconst messages: [string,string][] = ' +
    JSON.stringify([...pairs], null, 2) +
    '\nexport function translateKnown(value:string, english:boolean):string {const pair=messages.find(([fr,en])=>fr===value||en===value);return pair ? pair[english?1:0] : value}\n',
)
