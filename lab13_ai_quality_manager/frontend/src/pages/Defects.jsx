import { useMemo, useState } from 'react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { C } from '../api'
import { Card, ChartTip, Loading, Page, Src, axisProps, useApi } from '../components/ui'

export default function Defects() {
  const { data: d, error, loading } = useApi('/api/defects')
  const [cat, setCat] = useState('all')
  const [status, setStatus] = useState('all')
  const [q, setQ] = useState('')
  const cats = useMemo(() => (d ? [...new Set(d.registry.map((r) => r.category))] : []), [d])
  const statuses = useMemo(() => (d ? [...new Set(d.registry.map((r) => r.status))] : []), [d])
  const rows = useMemo(() => (d ? d.registry.filter((r) => (cat === 'all' || r.category === cat) && (status === 'all' || r.status === status)
    && (!q || `${r.id} ${r.title} ${r.cause}`.toLowerCase().includes(q.toLowerCase()))) : []), [d, cat, status, q])
  const byCat = useMemo(() => cats.map((c) => ({ name: c, n: d.registry.filter((r) => r.category === c).length })), [cats, d])
  const evalTypes = useMemo(() => (d ? Object.entries(d.eval_error_types).map(([k, v]) => ({ name: k, n: v })) : []), [d])

  return (
    <Page title="Defect Analysis" subtitle="Дефекты и сбои из всех реальных источников PetHome: трекер UAT (ЛЗ 11), задачи security и инцидентов в GitHub, неуспешные запуски CI, разбор ошибок ИИ-подбора (ЛЗ 12).">
      <Loading error={error} loading={loading}>
        {d && <>
          <div className="grid gap-4 lg:grid-cols-2">
            <Card title="Реестр по категориям">
              <div className="h-60">
                <ResponsiveContainer>
                  <BarChart data={byCat} layout="vertical" margin={{ left: 20 }}>
                    <CartesianGrid stroke={C.grid} horizontal={false} />
                    <XAxis type="number" allowDecimals={false} {...axisProps} />
                    <YAxis type="category" dataKey="name" width={190} {...axisProps} />
                    <Tooltip content={<ChartTip />} cursor={{ fill: '#ffffff08' }} />
                    <Bar dataKey="n" name="Записей" fill={C.s1} radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>
            <Card title="Частота типов ошибок ИИ-подбора (errors.csv, эталон v2)" right={<Src href={d.eval_errors_source} />}>
              <div className="h-60">
                <ResponsiveContainer>
                  <BarChart data={evalTypes} layout="vertical" margin={{ left: 20 }}>
                    <CartesianGrid stroke={C.grid} horizontal={false} />
                    <XAxis type="number" allowDecimals={false} {...axisProps} />
                    <YAxis type="category" dataKey="name" width={230} {...axisProps} tick={{ fill: C.axis, fontSize: 10 }} />
                    <Tooltip content={<ChartTip />} cursor={{ fill: '#ffffff08' }} />
                    <Bar dataKey="n" name="Случаев" fill={C.s2} radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <p className="text-xs text-slate-400">{d.eval_rows} строк разбора по всем вариантам A–D3; одна строка может иметь несколько типов.</p>
            </Card>
          </div>

          <Card title={`Реестр дефектов и сбоев (${rows.length})`} right={
            <div className="flex flex-wrap gap-2">
              <input className="input w-44" placeholder="Поиск…" value={q} onChange={(e) => setQ(e.target.value)} />
              <select className="input w-auto" value={cat} onChange={(e) => setCat(e.target.value)}><option value="all">Все категории</option>{cats.map((c) => <option key={c}>{c}</option>)}</select>
              <select className="input w-auto" value={status} onChange={(e) => setStatus(e.target.value)}><option value="all">Все статусы</option>{statuses.map((c) => <option key={c}>{c}</option>)}</select>
            </div>}>
            <div className="overflow-x-auto">
              <table className="tbl">
                <thead><tr><th>ID</th><th>Категория</th><th>Описание</th><th>Серьёзность</th><th>Статус</th><th>Подтверждённая причина</th><th>Источник</th></tr></thead>
                <tbody>{rows.map((r) => (
                  <tr key={r.id + r.category}>
                    <td className="whitespace-nowrap text-xs">{r.id}</td><td className="text-xs text-slate-400">{r.category}</td><td>{r.title}{r.date && <span className="text-xs text-slate-500"> · {r.date}</span>}</td>
                    <td>{r.severity}</td><td>{r.status}</td><td className="text-xs text-slate-300">{r.cause}</td><td><Src href={r.source} /></td>
                  </tr>))}</tbody>
              </table>
            </div>
          </Card>

          <Card title="Подтверждённые причины ошибок ИИ-подбора (разбор ЛЗ 12)" right={<Src href={d.confirmed_causes_source} />}>
            <p className="mb-3 text-xs text-slate-400">{d.confirmed_intro}</p>
            <div className="overflow-x-auto">
              <table className="tbl">
                <thead><tr><th>Сценарий</th><th>Тип</th><th>Причина</th><th>Исправление</th><th>Повторная проверка</th></tr></thead>
                <tbody>{d.confirmed_causes.map((c, i) => (
                  <tr key={i}><td className="text-xs">{c.id}</td><td className="text-xs">{c.type}</td><td className="text-xs">{c.cause}</td><td className="text-xs">{c.fix}</td><td className="text-xs">{c.retest}</td></tr>
                ))}</tbody>
              </table>
            </div>
          </Card>
          <Card title="Действия после инцидента (ЛЗ 11)" right={<span className="text-xs text-slate-400">статусы по файлу на {d.incident_actions.as_of}</span>}>
            <table className="tbl"><thead><tr><th>ID</th><th>Действие</th><th>Срок</th><th>Статус</th><th>Критерий</th></tr></thead>
              <tbody>{d.incident_actions.rows.map((r) => <tr key={r.ID}><td>{r.ID}</td><td>{r['Действие']}</td><td>{r['Срок']}</td><td>{r['Статус']}</td><td className="text-xs">{r['Критерий проверки']}</td></tr>)}</tbody></table>
          </Card>
        </>}
      </Loading>
    </Page>
  )
}
