import { Fragment, useMemo, useState } from 'react'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Download, UserCheck } from 'lucide-react'
import { api, C } from '../api'
import { Card, ChartTip, Loading, Page, Src, Verdict, axisProps, download, useApi } from '../components/ui'

function Editor({ c, types, onDone }) {
  const [f, setF] = useState({ verdict: c.verdict, error_type: c.error_type || '', actual: c.actual || '', source: c.source || '', fix: c.fix || '', checked_by: c.checked_by || '' })
  const [err, setErr] = useState('')
  const opts = f.verdict === 'semantic' ? types.semantic : f.verdict === 'stylistic' ? types.stylistic : []
  async function save() {
    try { await api.put(`/api/claims/${c.id}`, { ...f, error_type: f.error_type || null }); onDone() } catch (e) { setErr(e.message) }
  }
  return (
    <div className="grid gap-2 rounded-lg bg-slate-950/70 p-3 sm:grid-cols-2">
      <div><label className="label">Вердикт</label>
        <select className="input" value={f.verdict} onChange={(e) => setF({ ...f, verdict: e.target.value, error_type: '' })}>
          <option value="pending">не проверено</option><option value="correct">верно</option><option value="semantic">смысловая ошибка</option><option value="stylistic">стилистическая ошибка</option>
        </select></div>
      <div><label className="label">Тип ошибки</label>
        <select className="input" value={f.error_type} onChange={(e) => setF({ ...f, error_type: e.target.value })} disabled={!opts.length}>
          <option value="">—</option>{opts.map((o) => <option key={o}>{o}</option>)}
        </select></div>
      <div className="sm:col-span-2"><label className="label">Как на самом деле</label><input className="input" value={f.actual} onChange={(e) => setF({ ...f, actual: e.target.value })} /></div>
      <div><label className="label">Ссылка на источник</label><input className="input" value={f.source} onChange={(e) => setF({ ...f, source: e.target.value })} /></div>
      <div><label className="label">Кто проверил</label><input className="input" value={f.checked_by} onChange={(e) => setF({ ...f, checked_by: e.target.value })} /></div>
      <div className="sm:col-span-2"><label className="label">Исправление</label><input className="input" value={f.fix} onChange={(e) => setF({ ...f, fix: e.target.value })} /></div>
      <div className="sm:col-span-2 flex items-center gap-2"><button className="btn-primary" onClick={save}>Сохранить</button>{err && <span className="text-xs text-rose-300">{err}</span>}</div>
    </div>
  )
}

export default function Journal() {
  const [pv, setPv] = useState('')
  const [verdict, setVerdict] = useState('')
  const [period, setPeriod] = useState('')
  const [all, setAll] = useState(false)
  const url = `/api/journal?experiment_only=${!all}` + (pv ? `&prompt_version=${pv}` : '') + (verdict ? `&verdict=${verdict}` : '') + (period ? `&period_id=${period}` : '')
  const { data: d, error, loading, reload } = useApi(url, [url])
  const [edit, setEdit] = useState(null)
  const [who, setWho] = useState('')
  const cmp = d?.compare || {}
  const chart = useMemo(() => Object.entries(cmp).map(([v, x]) => ({ name: v, semantic: +(100 * x.semantic_rate).toFixed(1), stylistic: +(100 * x.stylistic_rate).toFixed(1) })), [cmp])

  async function confirm(c, val) {
    if (!who.trim()) { alert('Введите имя проверяющего вверху страницы'); return }
    await api.post(`/api/claims/${c.id}/confirm`, { confirmed_by: who.trim(), confirmed: val }); reload()
  }

  return (
    <Page title="Error Journal" subtitle="Журнал всех утверждений модели: что написала модель, как на самом деле, источник, тип ошибки, исправление. Смысловые ошибки меняют смысл (числа, даты, причины); стилистические — нет."
      actions={<button className="btn-ghost" onClick={() => download('/api/journal/xlsx')}><Download size={14} /> Excel</button>}>
      <Loading error={error} loading={loading && !d}>
        {d && <>
          <div className="grid gap-4 lg:grid-cols-3">
            <Card title="Сравнение промптов V1 и V2 (эксперимент)" className="lg:col-span-2">
              <div className="overflow-x-auto">
                <table className="tbl">
                  <thead><tr><th>Промпт</th><th>Отчётов</th><th>Утверждений</th><th>Смысловых</th><th>Стилистических</th><th>Доля смысловых</th><th>Доля всех ошибок</th><th>Ошибки отчёта (объём/формат)</th><th>Слов, ср.</th></tr></thead>
                  <tbody>{Object.entries(cmp).map(([v, x]) => (
                    <tr key={v}><td className="font-semibold text-white">{v}</td><td>{x.reports.length}</td><td>{x.claims}</td><td className="text-rose-300">{x.semantic}</td><td className="text-amber-300">{x.stylistic}</td>
                      <td className="tabular-nums">{(100 * x.semantic_rate).toFixed(1)} %</td><td className="tabular-nums">{(100 * x.error_rate).toFixed(1)} %</td><td>{x.report_semantic + x.report_stylistic}</td><td>{x.avg_words}</td></tr>))}</tbody>
                </table>
              </div>
              <p className="mt-2 text-xs text-slate-400">Методика одинакова для V1 и V2: доля = утверждения с ошибкой / все утверждения отчётов эксперимента (одно утверждение — один вердикт по главной ошибке). Ошибки уровня отчёта (объём, формат) считаются отдельно. Данные, модель, temperature и seed одинаковые.</p>
            </Card>
            <Card title="Доля ошибочных утверждений, %">
              <div className="h-52">
                <ResponsiveContainer>
                  <BarChart data={chart} barGap={2}>
                    <CartesianGrid stroke={C.grid} vertical={false} />
                    <XAxis dataKey="name" {...axisProps} />
                    <YAxis {...axisProps} unit="%" />
                    <Tooltip content={<ChartTip unit="%" />} cursor={{ fill: '#ffffff08' }} />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Bar dataKey="semantic" name="Смысловые" stackId="a" fill={C.bad} />
                    <Bar dataKey="stylistic" name="Стилистические" stackId="a" fill={C.warn} radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>

          <Card title={`Утверждения (${d.claims.length})`} right={
            <div className="flex flex-wrap items-center gap-2">
              <select className="input w-auto" value={pv} onChange={(e) => setPv(e.target.value)}><option value="">Все промпты</option><option>V1</option><option>V2</option></select>
              <select className="input w-auto" value={period} onChange={(e) => setPeriod(e.target.value)}><option value="">Все периоды</option><option>S1</option><option>S2</option></select>
              <select className="input w-auto" value={verdict} onChange={(e) => setVerdict(e.target.value)}><option value="">Все вердикты</option><option value="semantic">Смысловые</option><option value="stylistic">Стилистические</option><option value="correct">Верные</option><option value="pending">Не проверено</option></select>
              <label className="flex items-center gap-1 text-xs text-slate-300"><input type="checkbox" checked={all} onChange={(e) => setAll(e.target.checked)} /> включая отчёты вне эксперимента</label>
            </div>}>
            <div className="mb-3 flex flex-wrap items-center gap-2 text-xs text-slate-300">
              <UserCheck size={14} /> Проверяющий (человек): <input className="input w-56" value={who} onChange={(e) => setWho(e.target.value)} placeholder="Имя и фамилия" />
              <span className="text-slate-500">— для отметки «подтверждено человеком»</span>
            </div>
            <div className="overflow-x-auto">
              <table className="tbl">
                <thead><tr><th>Отчёт</th><th>№</th><th>Утверждение модели</th><th>Вердикт</th><th>Тип</th><th>Как на самом деле</th><th>Источник</th><th>Исправление</th><th>Человек</th><th></th></tr></thead>
                <tbody>{d.claims.map((c) => (
                  <Fragment key={c.id}>
                    <tr>
                      <td className="whitespace-nowrap text-xs">№{c.report_id} {c.period_id} {c.prompt_version}</td><td>{c.idx}</td>
                      <td className="max-w-md text-xs">{c.text}{c.auto_flags.length > 0 && <div className="text-amber-300/80">⚑ {c.auto_flags.join('; ')}</div>}</td>
                      <td><Verdict v={c.verdict} /></td><td className="text-xs">{c.error_type}</td><td className="max-w-xs text-xs text-slate-300">{c.actual}</td>
                      <td><Src href={c.source} /></td><td className="max-w-xs text-xs">{c.fix}</td>
                      <td className="text-xs">{c.human_confirmed ? <span className="text-emerald-300">✓ {c.confirmed_by}</span> : <button className="btn-ghost px-2 py-1 text-xs" onClick={() => confirm(c, true)}>Подтвердить</button>}</td>
                      <td><button className="btn-ghost px-2 py-1 text-xs" onClick={() => setEdit(edit === c.id ? null : c.id)}>{edit === c.id ? 'Закрыть' : 'Изменить'}</button></td>
                    </tr>
                    {edit === c.id && <tr key={c.id + 'e'}><td colSpan={10}><Editor c={c} types={d.error_types} onDone={() => { setEdit(null); reload() }} /></td></tr>}
                  </Fragment>))}</tbody>
              </table>
            </div>
          </Card>
          <Card title="Ошибки уровня отчёта">
            <table className="tbl"><thead><tr><th>Отчёт</th><th>Класс</th><th>Тип</th><th>Описание</th><th>Исправление</th><th>Проверил</th></tr></thead>
              <tbody>{d.report_issues.map((i) => <tr key={i.id}><td className="text-xs">№{i.report_id} {i.period_id} {i.prompt_version}</td><td>{i.kind === 'semantic' ? 'смысловая' : 'стилистическая'}</td><td>{i.error_type}</td><td className="text-xs">{i.description}</td><td className="text-xs">{i.fix}</td><td className="text-xs">{i.checked_by}</td></tr>)}</tbody></table>
          </Card>
        </>}
      </Loading>
    </Page>
  )
}
