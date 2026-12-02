import { useState } from 'react'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { C, fmt } from '../api'
import { Card, ChartTip, Loading, Page, Src, Tabs, axisProps, useApi } from '../components/ui'

function Confusion({ m, classes }) {
  if (!m) return null
  const cols = [...new Set(Object.values(m).flatMap((r) => Object.keys(r)))].filter((c) => Object.values(m).some((r) => r[c]))
  const max = Math.max(...Object.values(m).flatMap((r) => Object.values(r)))
  return (
    <div className="overflow-x-auto">
      <table className="text-xs">
        <thead><tr><th className="p-2 text-left text-slate-400">Эталон ↓ / Ответ →</th>{cols.map((c) => <th key={c} className="p-2 text-slate-400">{c}</th>)}</tr></thead>
        <tbody>{(classes || Object.keys(m)).filter((r) => m[r]).map((r) => (
          <tr key={r}><td className="p-2 font-medium text-slate-300">{r}</td>
            {cols.map((c) => {
              const v = m[r][c] || 0
              const a = max ? v / max : 0
              return <td key={c} className="p-2 text-center tabular-nums" title={`${r} → ${c}: ${v}`}
                style={{ background: `rgba(57,135,229,${0.08 + a * 0.75})`, color: a > 0.5 ? '#fff' : '#cbd5e1', border: r === c ? '2px solid #e2e8f0' : '2px solid #0f172a' }}>{v}</td>
            })}
          </tr>))}</tbody>
      </table>
    </div>
  )
}

export default function Quality() {
  const { data: d, error, loading } = useApi('/api/quality')
  const [ds, setDs] = useState('recommender')
  const [variant, setVariant] = useState(null)
  const src = d?.[ds]
  const v = src && (src.variants.find((x) => x.key === variant) || src.variants[0])

  return (
    <Page title="Quality Metrics" subtitle="Accuracy, Precision, Recall, F1 и матрица ошибок — только для задач, где есть эталонная разметка. Доля успешных тестов — по прогонам pytest.">
      <Loading error={error} loading={loading}>
        {d && <>
          <Tabs value={ds} onChange={(k) => { setDs(k); setVariant(null) }} items={[['recommender', 'ИИ-подбор питомца (эталон v2)'], ['triage', 'Сортировка заявок (черновые метки)']]} />
          <Card title={src.title} right={<Src href={src.source}>источник</Src>}>
            <p className="mb-3 text-xs text-slate-400">Модель {src.model} · {src.date?.slice(0, 10)} · {ds === 'recommender' ? `${src.n_scenarios} сценариев` : `${src.n} примеров`}. {src.note}</p>
            <div className="overflow-x-auto">
              <table className="tbl">
                <thead><tr><th>Вариант</th><th>Accuracy</th><th>Macro Precision</th><th>Macro Recall</th><th>Macro F1</th>{ds === 'recommender' && <th>Нарушения</th>}</tr></thead>
                <tbody>{src.variants.map((x) => (
                  <tr key={x.key} onClick={() => setVariant(x.key)} className={`cursor-pointer hover:bg-slate-800/40 ${v?.key === x.key ? 'bg-indigo-500/10' : ''}`}>
                    <td>{x.name}</td><td className="tabular-nums">{fmt(x.accuracy)}</td><td className="tabular-nums">{fmt(x.macro_precision)}</td>
                    <td className="tabular-nums">{fmt(x.macro_recall)}</td><td className="font-semibold tabular-nums text-white">{fmt(x.macro_f1)}</td>
                    {ds === 'recommender' && <td className="tabular-nums">{x.violations}/{x.recommended_items}</td>}
                  </tr>))}</tbody>
              </table>
            </div>
          </Card>
          <div className="grid gap-4 lg:grid-cols-2">
            <Card title={`Macro F1 по вариантам`}>
              <div className="h-64">
                <ResponsiveContainer>
                  <BarChart data={src.variants.map((x) => ({ name: x.key, f1: +x.macro_f1.toFixed(3) }))}>
                    <CartesianGrid stroke={C.grid} vertical={false} />
                    <XAxis dataKey="name" {...axisProps} />
                    <YAxis domain={[0, 1]} {...axisProps} />
                    <Tooltip content={<ChartTip />} cursor={{ fill: '#ffffff08' }} />
                    <Bar dataKey="f1" name="Macro F1" fill={C.s1} radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>
            <Card title={`Матрица ошибок: ${v?.name}`}>
              <Confusion m={v?.confusion} classes={src.classes} />
              <p className="mt-2 text-xs text-slate-400">Выберите вариант в таблице выше. Диагональ — верные ответы.</p>
            </Card>
          </div>
          <Card title={`Precision / Recall / F1 по классам: ${v?.name}`}>
            <div className="h-64">
              <ResponsiveContainer>
                <BarChart data={Object.entries(v?.per_class || {}).map(([k, m]) => ({ name: k, P: +m.precision.toFixed(3), R: +m.recall.toFixed(3), F1: +m.f1.toFixed(3) }))} barGap={2}>
                  <CartesianGrid stroke={C.grid} vertical={false} />
                  <XAxis dataKey="name" {...axisProps} />
                  <YAxis domain={[0, 1]} {...axisProps} />
                  <Tooltip content={<ChartTip />} cursor={{ fill: '#ffffff08' }} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Bar dataKey="P" name="Precision" fill={C.s1} radius={[4, 4, 0, 0]} />
                  <Bar dataKey="R" name="Recall" fill={C.s2} radius={[4, 4, 0, 0]} />
                  <Bar dataKey="F1" name="F1" fill={C.s3} radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>
          <div className="grid gap-4 lg:grid-cols-2">
            <Card title="Доля успешных автотестов (pytest)">
              <table className="tbl"><thead><tr><th>Коммит</th><th>Успешно / всего</th><th>Доля</th></tr></thead>
                <tbody>{d.tests.map((t) => <tr key={t.sha}><td><Src href={t.source}>{t.sha}</Src></td><td className="tabular-nums">{t.passed} / {t.total}</td><td className="tabular-nums">{t.rate} %</td></tr>)}</tbody></table>
            </Card>
            <Card title="Неприменимые метрики">
              <ul className="space-y-2 text-sm">{d.not_applicable.map((n) => <li key={n.metric}><b className="text-slate-100">{n.metric}</b> — <span className="text-slate-400">{n.reason}</span></li>)}</ul>
            </Card>
          </div>
        </>}
      </Loading>
    </Page>
  )
}
