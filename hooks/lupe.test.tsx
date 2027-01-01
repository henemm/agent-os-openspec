// Lupe unter Bildern (#1693). Lauf: claude plugin test . (im Repo-Ordner)
import { expect, mock, test } from 'claude-code/testing'

const lese = (file_path: string, mehr = {}) =>
  ({ tool: 'Read', input: { file_path }, isRunning: false, isErrored: false, isInterrupted: false, ...mehr })

const gruppe = (calls: unknown[]) =>
  ({ plugin: 'agent-os-openspec', surface: 'terminal', component: 'ToolGroup', props: { calls } }) as any

const geschickt = (attachments: unknown[]) =>
  ({ plugin: 'agent-os-openspec', surface: 'terminal', component: 'ToolResult',
     props: { tool: 'SendUserFile', isErrored: false, output: { attachments } } }) as any

const knopf = (ui: any) => ui.find({ key: 'openspec-lupe' })

test('Klick auf die Lupe ruft die Großansicht mit genau den Bildern der Zeile', async ($, on) => {
  mock.env(on, { HC_TERMINAL_ID: 't1' })
  const rufe: readonly string[][] = []
  on('process.run', (_, e) => {
    ;(rufe as any).push(e.argv)
    return { value: { exitCode: 0, stdout: '', stderr: '' } } as any
  })
  const ui = await $.ui.mount(gruppe([lese('/a/eins.png'), lese('/a/text.md'), lese('/a/zwei.JPG')]))
  expect(JSON.stringify(await knopf(ui))).toContain('Groß ansehen (2 Bilder)')
  await ui.press({ key: 'openspec-lupe' })
  expect(rufe.length).toBe(1)
  expect(rufe[0]!.at(-2)).toBe('t1')
  expect(JSON.parse(rufe[0]!.at(-1)!).p).toEqual(['/a/eins.png', '/a/zwei.JPG'])
  await ui.unmount()
})

test('antwortet die App nicht, sagt es ein Hinweis', async ($, on) => {
  mock.env(on, { HC_TERMINAL_ID: 't1' })
  on('process.run', () => ({ value: { exitCode: 1, stdout: '', stderr: '' } }) as any)
  const hinweise: string[] = []
  on('ui.toast', (_, e) => { hinweise.push(JSON.stringify(e)); return { value: undefined } as any })
  const ui = await $.ui.mount(gruppe([lese('/a/eins.png')]))
  await ui.press({ key: 'openspec-lupe' })
  expect(hinweise.join()).toContain('nicht geantwortet')
  await ui.unmount()
})

test('geschicktes Bild bekommt die Lupe', async ($, on) => {
  mock.env(on, { HC_TERMINAL_ID: 't1' })
  const ui = await $.ui.mount(geschickt([{ path: '/a/eins.png' }]))
  expect(JSON.stringify(await knopf(ui))).toContain('Groß ansehen')
  await ui.unmount()
})

test('keine Lupe ohne fertiges Bild', async ($, on) => {
  mock.env(on, { HC_TERMINAL_ID: 't1' })
  for (const c of [lese('/a/x.md'), lese('/a/x.png', { isRunning: true }), lese('/a/x.png', { isErrored: true })]) {
    const ui = await $.ui.mount(gruppe([c]))
    expect(await knopf(ui)).toBeUndefined()
    await ui.unmount()
  }
})

const suchpfadNachAnzeige = async ($: any, on: any, umgebung: Record<string, string>) => {
  mock.env(on, umgebung)
  let gesetzt: string | undefined
  on('env.set', (_: any, e: any) => { gesetzt = e.value; return { value: {} } as any })
  const ui = await $.ui.mount(gruppe([lese('/a/eins.png')]))
  await ui.unmount()
  return gesetzt
}

test('neben einem Bild führt der Klick auf den Dateinamen zum Vorschalter, genau einmal', async ($, on) => {
  const pfad = await suchpfadNachAnzeige($, on, { HC_TERMINAL_ID: 't1', PATH: '/alt/hooks/klick/bin:/usr/bin:/bin' })
  expect(pfad).toMatch(/^\/.+\/hooks\/klick\/bin:\/usr\/bin:\/bin$/)
  expect(pfad).not.toContain('/alt/')
})

test('abgeschaltet bleibt der Suchpfad unberührt', async ($, on) => {
  expect(await suchpfadNachAnzeige($, on, { HC_TERMINAL_ID: 't1', OPENSPEC_BILD_KLICK: '0', PATH: '/usr/bin' })).toBeUndefined()
})

test('keine Lupe außerhalb von Herdr', async ($, on) => {
  mock.env(on, {})
  const ui = await $.ui.mount(gruppe([lese('/a/eins.png')]))
  expect(await knopf(ui)).toBeUndefined()
  await ui.unmount()
})
