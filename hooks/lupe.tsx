// Lupe unter Bildern (#1693): „🔍 Groß ansehen“ direkt unter jedem gelesenen oder geschickten Bild.
// Der Klick setzt die Marke openspec.bild an das eigene Terminal; das Cockpit in der Herdr-App, an der
// der Nutzer sitzt, sieht sie, öffnet die Großansicht und löscht die Marke. Ohne Herdr keine Lupe.
// Ein Klick auf den Dateinamen neben dem Bild geht denselben Weg über hooks/klick/bin/open.
import type { Register } from 'claude-code'

const BILD = /\.(png|jpe?g|gif|webp)$/i
const MELDUNG = 'Die große Ansicht hat nicht geantwortet. Mit ⇧⌘I siehst du alle Bilder dieser Sitzung.'

const nurBilder = (liste: unknown[]): string[] =>
  [...new Set(liste.filter((p): p is string => typeof p === 'string' && p.startsWith('/') && BILD.test(p)))]

const text = (n: number) => '\u{1F50D} Groß ansehen' + (n > 1 ? ` (${n} Bilder)` : '')

async function oeffnen($: any, terminal: string, pfade: string[]) {
  const marke = JSON.stringify({ n: String(Math.random()).slice(2), p: pfade })
  const lauf = await $.process.run(['sh', $.plugin.root + '/hooks/klick/gross.sh', terminal, marke]).catch(() => null)
  if (lauf?.exitCode !== 0) $.ui.toast(MELDUNG)
}

// Claude Code sucht `open` beim Klick auf den Dateinamen im Suchpfad: unser Ordner steht dort vorn, genau
// einmal, auch nach einem Update des Plugins. Aus mit OPENSPEC_BILD_KLICK=0.
async function dateinamenKlick($: any) {
  if (await $.env.get('OPENSPEC_BILD_KLICK') === '0') return
  const ordner = $.plugin.root + '/hooks/klick/bin'
  const pfad = (await $.env.get('PATH')) ?? ''
  if (!pfad || pfad.startsWith(ordner + ':')) return
  const rest = pfad.split(':').filter((o: string) => !o.endsWith('/hooks/klick/bin'))
  await $.env.set('PATH', [ordner, ...rest].join(':'))
}

async function mitLupe($: any, e: any, zeile: any, pfade: string[]) {
  if (!pfade.length || e.surface !== 'terminal') return zeile
  const terminal = await $.env.get('HC_TERMINAL_ID')
  if (!terminal) return zeile
  await dateinamenKlick($).catch(() => null)
  const { Box, Button } = $.ui.resolve(e)
  return <Box flexDirection="column">{zeile}<Box><Button key="openspec-lupe" plain onPress={() => oeffnen($, terminal, pfade)}>{text(pfade.length)}</Button></Box></Box>
}

export const register: Register = (on) => {
  on('ui.render', { component: 'ToolGroup' }, async ($, e, next) => {
    const zeile = await next(e)
    const fertig = e.props.calls.filter(c => c.tool === 'Read' && !c.isRunning && !c.isErrored && !c.isInterrupted)
    return mitLupe($, e, zeile, nurBilder(fertig.map(c => (c.input as any)?.file_path)))
  })

  on('ui.render', { component: 'ToolResult' }, async ($, e, next) => {
    const zeile = await next(e)
    if (e.props.tool !== 'SendUserFile' || e.props.isErrored) return zeile
    const anhaenge = (e.props.output as any)?.attachments
    return mitLupe($, e, zeile, nurBilder(Array.isArray(anhaenge) ? anhaenge.map((a: any) => a?.path) : []))
  })
}
