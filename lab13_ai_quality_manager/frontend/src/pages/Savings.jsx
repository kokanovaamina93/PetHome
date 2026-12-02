import { useState } from 'react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { AlertTriangle, Download, Plus, Trash2 } from 'lucide-react'
import { api, C, fmt } from '../api'
import { Card, ChartTip, Kpi, Loading, Page, axisProps, download, useApi } from '../components/ui'

function EntryForm({ kind, onAdded }) {
  const [f, setF] = useState({ label: kind === 'manual' ? 'Ручной отчёт о качестве' : 'Разработка автоматизации', minutes: '', entry_date: new Date().toISOString().slice(0, 10), note: '' })
  const [err, setErr] = useState('')
  async function add() {
    setErr('')
    try { await api.post('/api/time-entries', { kind, ...f, minutes: Number(f.minutes) }); setF({ ...f, minutes: '', note: '' }); onAdded() } catch (e) { setErr(e.message) }
  }
  return (
    <div className="grid gap-2 sm:grid-cols-4">
      <input className="input sm:col-span-2" value={f.label} onChange={(e) => setF({ ...f, label: e.target.value })} placeholder="Описание" />
      <input className="input" type="number" min="1" step="1" value={f.minutes} onChange={(e) => setF({ ...f, minutes: e.target.value })} placeholder="Минуты" />
      <input className="input" type="date" value={f.entry_date} onChange={(e) => setF({ ...f, entry_date: e.target.value })} />
      <input className="input sm:col-span-3" value={f.note} onChange={(e) => setF({ ...f, note: e.target.value })} placeholder={kind === 'manual' ? 'Как замеряли: за какой период готовили отчёт, какие источники открывали' : 'Что входит (сбор данных, промпты, UI, проверка…)'} />
      <button className="btn-primary justify-center" onClick={add} disabled={!(Number(f.minutes) > 0)}><Plus size={14} /> Добавить</button>
      {err && <p className="text-xs text-rose-300 sm:col-span-4">{err}</p>}
    </div>
  )
}

export default function Savings() {
  const { data: s, error, loading, reload } = useApi('/api/savings')
  async function del(id) { await api.del(`/api/time-entries/${id}`); reload() }
  const ready = s && s.net_saving_min !== undefined
  const neg = ready && s.net_saving_min <= 0

  return (
    <Page title="Time Savings" subtitle="Честный расчёт: время вручную − (генерация + проверка + правка). Разработка учитывается в сроке окупаемости. Значения вводятся только по реальным замерам."
      actions={<button className="btn-ghost" onClick={() => download('/api/time/xlsx')}><Download size={14} /> Excel</button>}>
      <Loading error={error} loading={loading && !s}>
        {s && <>
          {!ready && <div className="card flex gap-2 text-sm text-amber-200"><AlertTriangle size={16} className="mt-0.5 shrink-0" /> Расчёт ещё не выполнен: {s.missing?.join('; ')}. Время проверки и правки записывается таймерами на странице AI Reports («Записать») и входит в расчёт после утверждения отчёта человеком.</div>}
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <Kpi label="Вручную, среднее" value={s.manual_avg_min != null ? `${fmt(s.manual_avg_min, 1)} мин` : '—'} sub={`замеров: ${s.manual.length} из 3`} />
            <Kpi label="С ИИ: генерация + проверка + правка" value={ready ? `${fmt(s.ai_total_min, 1)} мин` : '—'} sub={`${fmt(s.gen_min, 2)} + ${fmt(s.review_min, 1)} + ${fmt(s.fix_min, 1)}`} />
            <Kpi label="Чистая экономия на отчёт" value={ready ? `${fmt(s.net_saving_min, 1)} мин` : '—'} sub={ready ? `${fmt(s.saving_pct, 1)} %` : ''} tone={ready ? (neg ? 'bad' : 'good') : undefined} />
            <Kpi label="Окупаемость" value={ready && s.payback_reports != null ? `${fmt(s.payback_reports, 1)} отч.` : ready ? 'нет' : '—'} sub={s.dev_hours != null ? `разработка ${s.dev_hours} ч; ${ready && s.payback_weeks != null ? `${s.payback_weeks} нед.` : ''}` : 'введите время разработки'} tone={ready && neg ? 'bad' : undefined} />
          </div>
          {s.review_status && <div className="card space-y-1 text-sm text-slate-300">
            <div className="font-medium text-slate-100">Статус замеров (записано {s.review_status.recorded})</div>
            <div>{s.review_status.manual_context}</div>
            <div className="text-amber-200">Проверка: {s.review_status.review_reason}</div>
            <div className="text-amber-200">Правка: {s.review_status.fix_reason}</div>
            <div className="text-amber-200">{s.review_status.approval}</div>
          </div>}
          {!ready && s.breakeven_review_fix_min != null && <div className="card text-sm text-slate-200">
            Порог без выдуманных значений: среднее вручную {fmt(s.manual_avg_min, 1)} мин − генерация {fmt(s.gen_min, 2)} мин = <b>{fmt(s.breakeven_review_fix_min, 1)} мин</b>.
            Автоматизация даёт экономию, только если проверка и правка одного черновика вместе занимают меньше этого времени.
          </div>}
          {ready && <div className={`card text-sm ${neg ? 'text-rose-200' : 'text-slate-200'}`}>{s.payback_note}</div>}
          {ready && <Card title="Минут на один отчёт">
            <div className="h-56"><ResponsiveContainer>
              <BarChart data={[{ name: 'Вручную', v: s.manual_avg_min }, { name: 'Генерация', v: s.gen_min }, { name: 'Проверка', v: s.review_min }, { name: 'Правка', v: s.fix_min }, { name: 'Итого с ИИ', v: s.ai_total_min }]}>
                <CartesianGrid stroke={C.grid} vertical={false} /><XAxis dataKey="name" {...axisProps} /><YAxis {...axisProps} />
                <Tooltip content={<ChartTip unit=" мин" />} cursor={{ fill: '#ffffff08' }} />
                <Bar dataKey="v" name="Минуты" fill={C.s1} radius={[4, 4, 0, 0]} />
              </BarChart></ResponsiveContainer></div>
          </Card>}
          <div className="grid gap-4 lg:grid-cols-2">
            <Card title="Ручные замеры (минимум 3)">
              <EntryForm kind="manual" onAdded={reload} />
              <table className="tbl mt-4"><thead><tr><th>#</th><th>Описание</th><th>Мин</th><th>Дата</th><th></th></tr></thead>
                <tbody>{s.manual.map((m, i) => <tr key={m.id}><td>{i + 1}</td><td className="text-xs">{m.label}{m.note && <div className="text-slate-500">{m.note}</div>}</td><td className="tabular-nums">{m.minutes}</td><td className="text-xs">{m.entry_date}</td><td><button className="btn-ghost px-2 py-1" onClick={() => del(m.id)}><Trash2 size={13} /></button></td></tr>)}</tbody></table>
            </Card>
            <Card title="Время разработки автоматизации">
              <EntryForm kind="dev" onAdded={reload} />
              <table className="tbl mt-4"><thead><tr><th>Описание</th><th>Мин</th><th>Дата</th><th></th></tr></thead>
                <tbody>{s.dev.map((m) => <tr key={m.id}><td className="text-xs">{m.label}{m.note && <div className="text-slate-500">{m.note}</div>}</td><td className="tabular-nums">{m.minutes}</td><td className="text-xs">{m.entry_date}</td><td><button className="btn-ghost px-2 py-1" onClick={() => del(m.id)}><Trash2 size={13} /></button></td></tr>)}</tbody></table>
            </Card>
          </div>
          <p className="text-xs text-slate-500">Время генерации измеряется автоматически (среднее по всем отчётам). Время проверки и правки — средние по утверждённым отчётам, записанные таймерами. Окупаемость = часы разработки × 60 / чистая экономия на отчёт; при одном отчёте в неделю число отчётов равно числу недель.</p>
        </>}
      </Loading>
    </Page>
  )
}
