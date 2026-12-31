// Lupe unter Bildern (#1693): „🔍 Groß ansehen“ direkt unter jedem gelesenen oder geschickten Bild.
// Der Klick setzt die Marke openspec.bild an das eigene Terminal; das Cockpit in der Herdr-App, an der
// der Nutzer sitzt, sieht sie, öffnet die Großansicht und löscht die Marke. Ohne Herdr keine Lupe.
import type { Register } from 'claude-code'

const BILD = /\.(png|jpe?g|gif|webp)$/i
const MELDUNG = 'Die große Ansicht hat nicht geantwortet. Mit ⇧⌘I siehst du alle Bilder dieser Sitzung.'

// $1 Terminal, $2 Marke; Exit 0, sobald die App sie abgeholt hat (höchstens rund 5 s), sonst weg damit.
const RUFEN = `PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"
hc label "$1" "openspec.bild=$2" >/dev/null || exit 1
i=0
while [ $i -lt 25 ]; do
  sleep 0.2
  hc get --json "$1" | grep -q '"openspec.bild"' || exit 0
  i=$((i + 1))
done
hc label "$1" openspec.bild= >/dev/null
exit 1`

const nurBilder = (liste: unknown[]): string[] =>
  [...new Set(liste.filter((p): p is string => typeof p === 'string' && p.startsWith('/') && BILD.test(p)))]

const text = (n: number) => '\u{1F50D} Groß ansehen' + (n > 1 ? ` (${n} Bilder)` : '')

export const register: Register = (on) => {
  const mitLupe = async ($: any, e: any, zeile: any, pfade: string[]) => {
    const terminal = undefined // OFFEN #1693: Umgebungsvariable HC_TERMINAL_ID über die Mod-Schnittstelle lesen
    if (!pfade.length || !terminal || e.surface !== 'terminal') return zeile
    const { Box, Button } = $.ui.resolve(e)
    const oeffnen = async () => {
      const marke = JSON.stringify({ n: String(Math.random()).slice(2), p: pfade })
      const lauf = await $.process.run(['sh', '-c', RUFEN, 'sh', terminal, marke]).catch(() => null)
      if (lauf?.exitCode !== 0) $.ui.toast(MELDUNG)
    }
    return <Box flexDirection="column">{zeile}<Box><Button key="openspec-lupe" plain onPress={oeffnen}>{text(pfade.length)}</Button></Box></Box>
  }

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
