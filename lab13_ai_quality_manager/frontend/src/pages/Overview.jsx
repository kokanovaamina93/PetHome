import { useState } from 'react'
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { CheckCircle2, CircleDot, FlaskConical, GitPullRequest, RefreshCw, ShieldAlert, XCircle } from 'lucide-react'
import { api, C } from '../api'
import { Card, ChartTip, Kpi, Loading, Page, Src, axisProps, useApi } from '../components/ui'

export default function Overview() {
  const { data: d, error, loading, reload } = useApi('/api/overview')
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState('')

  async function refresh() {
    setBusy(true); setMsg('Сбор данных из GitHub…')
    try {
      await api.post('/api/collect')
      for (;;) {
        await new Promise((r) => setTimeout(r, 1500))
        const s = await api.get('/api/collect')
        if (s.job?.state !== 'running') {
          const errs = Object.entries(s.last?.items || {}).filter(([, v]) => v.error).map(([k, v]) => `${k}: ${v.error}`)
          setMsg(s.job?.state === 'error' ? `Ошибка: ${s.job.error}` : errs.length ? `Готово, часть из кэша — ${errs.join('; ')}` : 'Данные обновлены')
          break
        }
      }
      reload()
    } catch (e) { setMsg(e.message) } finally { setBusy(false) }
  }

  return (
    <Page title="Overview" subtitle="Общие показатели качества PetHome по данным GitHub, автотестов и трекеров ЛЗ 11–12. Все значения рассчитаны скриптами."
      actions={<button className="btn-primary" onClick={refresh} disabled={busy}><RefreshCw size={15} className={busy ? 'animate-spin' : ''} /> Обновить из GitHub</button>}>
      {msg && <div className="text-sm text-slate-300">{msg}</div>}
      <Loading error={error} loading={loading && !d}>
        {d && <>
          <div className="text-xs text-slate-400">Репозиторий <Src href={d.repo}>{d.repo.replace('https://github.com/', '')}</Src> · данные загружены {d.fetched_utc?.replace('T', ' ').slice(0, 16)} UTC</div>
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <Kpi label="Автотесты в main (S2)" value={d.tests_by_period.S2?.total ?? '—'} sub={`успешно ${d.tests_by_period.S2?.passed ?? '—'}, ошибок ${(d.tests_by_period.S2?.failed ?? 0) + (d.tests_by_period.S2?.errors ?? 0)}`} icon={FlaskConical} />
            <Kpi label="Успешные / неуспешные CI" value={`${d.ci_success} / ${d.ci_failure}`} sub={`всего запусков ${d.ci_runs}`} icon={CheckCircle2} />
            <Kpi label="Открытые задачи" value={d.issues_open} sub={`закрыто ${d.issues_closed} из ${d.issues_total}`} icon={CircleDot} />
            <Kpi label="Открытые дефекты (UAT)" value={d.uat_defects_open} sub={`задач security ${d.security_open} · задач с меткой bug ${d.bug_issues}`} icon={ShieldAlert} />
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <Card title="Запуски GitHub Actions по неделям">
              <div className="h-64">
                <ResponsiveContainer>
                  <BarChart data={d.weekly.filter((w) => w.ci_success + w.ci_failure > 0)} barGap={2}>
                    <CartesianGrid stroke={C.grid} vertical={false} />
                    <XAxis dataKey="week" {...axisProps} />
                    <YAxis allowDecimals={false} {...axisProps} />
                    <Tooltip content={<ChartTip />} cursor={{ fill: '#ffffff08' }} />
                    <Legend wrapperStyle={{ fontSize: 12, color: C.axis }} />
                    <Bar dataKey="ci_success" name="Успешные" stackId="a" fill={C.good} radius={[0, 0, 0, 0]} />
                    <Bar dataKey="ci_failure" name="Неуспешные" stackId="a" fill={C.bad} radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <p className="mt-2 text-xs text-slate-400">Недели без запусков скрыты. Источник: GitHub REST /actions/runs.</p>
            </Card>
            <Card title="Динамика задач: открытые на конец недели">
              <div className="h-64">
                <ResponsiveContainer>
                  <LineChart data={d.weekly}>
                    <CartesianGrid stroke={C.grid} vertical={false} />
                    <XAxis dataKey="week" {...axisProps} />
                    <YAxis allowDecimals={false} {...axisProps} />
                    <Tooltip content={<ChartTip />} />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Line dataKey="open_at_end" name="Открыто на конец недели" stroke={C.s1} strokeWidth={2} dot={{ r: 3 }} />
                    <Line dataKey="issues_closed" name="Закрыто за неделю" stroke={C.s2} strokeWidth={2} dot={{ r: 3 }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
              <p className="mt-2 text-xs text-slate-400">Состояние на конец недели восстановлено по событиям closed/reopened.</p>
            </Card>
          </div>

          <Card title="Прогоны автотестов PetHome (pytest на коммитах)">
            <div className="overflow-x-auto">
              <table className="tbl">
                <thead><tr><th>Коммит</th><th>Всего</th><th>Успешно</th><th>Неуспешно</th><th>Запуск</th></tr></thead>
                <tbody>
                  {d.test_runs.map((t) => (
                    <tr key={t.sha}>
                      <td><Src href={`${d.repo}/tree/${t.sha}/tests`}>{t.sha.slice(0, 7)}</Src></td>
                      <td className="tabular-nums">{t.total}</td>
                      <td className="tabular-nums text-emerald-300">{t.passed}</td>
                      <td className="tabular-nums">{t.failed + t.errors > 0 ? <span className="text-rose-300"><XCircle size={12} className="inline" /> {t.failed + t.errors}</span> : 0}</td>
                      <td className="text-xs text-slate-400">{t.ran_utc?.replace('T', ' ').slice(0, 16)} UTC</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="mt-2 text-xs text-slate-400">Логи GitHub Actions без токена недоступны, поэтому тесты воспроизводятся локально на состоянии main и веток на конец периода (git worktree, исходный проект не меняется).</p>
          </Card>
          <div className="flex items-center gap-2 text-xs text-slate-500"><GitPullRequest size={12} /> Периоды: {d.periods.map((p) => p.title).join(' · ')}</div>
        </>}
      </Loading>
    </Page>
  )
}
