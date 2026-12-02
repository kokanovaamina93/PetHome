import { Fragment, useMemo, useState } from 'react'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Info } from 'lucide-react'
import { C } from '../api'
import { Card, ChartTip, Loading, Page, Src, axisProps, useApi } from '../components/ui'

const CHART_KEYS = [
  ['issues_created', 'Задачи созданы'], ['issues_closed', 'Задачи закрыты'], ['pr_merged', 'PR слиты'],
  ['ci_success', 'CI успешно'], ['ci_failure', 'CI неуспешно'], ['deployments_vercel', 'Развёртывания Vercel'],
  ['main_commits', 'Коммиты main'],
]

export default function Sprints() {
  const { data: d, error, loading } = useApi('/api/sprints')
  const [group, setGroup] = useState('all')
  const [open, setOpen] = useState(null)
  const groups = useMemo(() => (d ? [...new Set(d.rows.map((r) => r.group))] : []), [d])
  const chart = useMemo(() => d ? CHART_KEYS.map(([k, l]) => {
    const r = d.rows.find((x) => x.key === k)
    const v = (f) => (f && typeof f.value === 'number' ? f.value : null)
    return { name: l, S1: v(r?.S1), S2: v(r?.S2) }
  }) : [], [d])

  return (
    <Page title="Sprint Analysis" subtitle="Сравнение двух прошедших отчётных периодов. Каждое значение — факт из словаря фактов с источником.">
      <Loading error={error} loading={loading}>
        {d && <>
          <div className="card flex gap-3 text-sm text-slate-300"><Info size={18} className="mt-0.5 shrink-0 text-amber-300" />
            <ul className="list-disc space-y-1 pl-4">{d.notes.map((n) => <li key={n}>{n}</li>)}</ul></div>
          <Card title={`${d.periods[0].title} vs ${d.periods[1].title}`}>
            <div className="h-72">
              <ResponsiveContainer>
                <BarChart data={chart} barGap={2}>
                  <CartesianGrid stroke={C.grid} vertical={false} />
                  <XAxis dataKey="name" {...axisProps} interval={0} angle={-15} textAnchor="end" height={55} />
                  <YAxis allowDecimals={false} {...axisProps} />
                  <Tooltip content={<ChartTip />} cursor={{ fill: '#ffffff08' }} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Bar dataKey="S1" name="Период 1 (02–15.11)" fill={C.s1} radius={[4, 4, 0, 0]} />
                  <Bar dataKey="S2" name="Период 2 (16–29.11)" fill={C.s2} radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>
          <Card title="Все факты по периодам" right={
            <select className="input w-auto" value={group} onChange={(e) => setGroup(e.target.value)}>
              <option value="all">Все группы</option>
              {groups.map((g) => <option key={g}>{g}</option>)}
            </select>}>
            <div className="overflow-x-auto">
              <table className="tbl">
                <thead><tr><th>Группа</th><th>Показатель</th><th>Период 1</th><th>Период 2</th><th>Источник</th></tr></thead>
                <tbody>
                  {d.rows.filter((r) => group === 'all' || r.group === group).map((r) => (
                    <Fragment key={r.key}>
                      <tr className="cursor-pointer hover:bg-slate-800/40" onClick={() => setOpen(open === r.key ? null : r.key)}>
                        <td className="text-xs text-slate-400">{r.group}</td>
                        <td>{r.label}</td>
                        {['S1', 'S2'].map((p) => (
                          <td key={p} className="tabular-nums">
                            {r[p] ? <><span className={r[p].value === 'нет данных' ? 'text-amber-300' : 'text-white'}>{String(r[p].value)}</span> <span className="text-xs text-slate-500">{r[p].unit} {r[p].id}</span></> : <span className="text-slate-500">—</span>}
                          </td>
                        ))}
                        <td><Src href={(r.S2 || r.S1)?.source} /></td>
                      </tr>
                      {open === r.key && (
                        <tr key={r.key + '_d'}><td colSpan={5} className="bg-slate-950/60 text-xs text-slate-300">
                          {['S1', 'S2'].map((p) => r[p] && (
                            <div key={p} className="mb-2">
                              <b>{p}:</b> метод — {r[p].method}; достоверность — {r[p].reliability}{r[p].note ? `; ${r[p].note}` : ''}
                              {r[p].items?.length > 0 && <ul className="mt-1 list-disc pl-5">{r[p].items.map((it, i) => <li key={i}>{it.url ? <a href={it.url} target="_blank" rel="noreferrer">{it.ref}</a> : it.ref} {it.title} {it.date}</li>)}</ul>}
                            </div>))}
                        </td></tr>
                      )}
                    </Fragment>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="mt-2 text-xs text-slate-400">Нажмите на строку, чтобы увидеть метод расчёта, ограничения и перечень задач/PR.</p>
          </Card>
        </>}
      </Loading>
    </Page>
  )
}
