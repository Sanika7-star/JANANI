// Verifies that en/hi/mr have identical keys and that every t('...') key used in the source exists.
import { readFileSync, readdirSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { pathToFileURL } from 'node:url'

const root = new URL('../src/', import.meta.url).pathname
const load = async n => (await import(pathToFileURL(join(root, 'i18n', `${n}.js`)).href)).default
const [en, hi, mr] = await Promise.all([load('en'), load('hi'), load('mr')])
let bad = 0
const fail = m => { bad++; console.error('✗', m) }

for (const [name, d] of [['hi', hi], ['mr', mr]]) {
  for (const k of Object.keys(en)) if (!(k in d)) fail(`${name} is missing "${k}"`)
  for (const k of Object.keys(d)) if (!(k in en)) fail(`${name} has extra key "${k}"`)
  for (const k of Object.keys(en)) {
    if (!(k in d)) continue
    const a = (en[k].match(/\{\w+\}/g) || []).sort().join(), b = (d[k].match(/\{\w+\}/g) || []).sort().join()
    if (a !== b) fail(`${name} "${k}" placeholders differ: ${a} vs ${b}`)
    if (!String(d[k]).trim()) fail(`${name} "${k}" is empty`)
  }
}

const files = []
const walk = dir => { for (const f of readdirSync(dir)) { const p = join(dir, f); statSync(p).isDirectory() ? (f !== 'i18n' && walk(p)) : /\.jsx?$/.test(f) && files.push(p) } }
walk(root)
const prefixes = ['priority', 'status', 'ms', 'sign', 'scheme', 'reason', 'doc', 'notif', 'time', 'sch', 'tl', 'triage', 'combo']
for (const f of files) {
  const src = readFileSync(f, 'utf8')
  for (const m of src.matchAll(/\bt\(\s*'([a-z0-9_.]+)'/g)) if (!(m[1] in en)) fail(`${f.replace(root, '')}: unknown key "${m[1]}"`)
  for (const m of src.matchAll(/\bt\(\s*`([a-z0-9_.]+)\.\$\{/g)) if (!prefixes.some(p => m[1] === p || m[1].startsWith(p + '.')) && !Object.keys(en).some(k => k.startsWith(m[1] + '.'))) fail(`${f.replace(root, '')}: no keys under "${m[1]}."`)
}
console.log(`${Object.keys(en).length} keys · en/hi/mr ${bad ? 'HAVE PROBLEMS' : 'in sync'}`)
process.exit(bad ? 1 : 0)
