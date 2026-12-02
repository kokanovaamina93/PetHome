import { useState } from 'react'
import { CheckCircle2, Github, Server, ShieldOff, Users, XCircle, Workflow } from 'lucide-react'
import { api } from '../api'
import { Card, Loading, Page, Src, useApi } from '../components/ui'

const Ok = ({ ok, children }) => <span className={`inline-flex items-center gap-1 ${ok ? 'text-emerald-300' : 'text-rose-300'}`}>{ok ? <CheckCircle2 size={14} /> : <XCircle size={14} />}{children}</span>

export default function Settings() {
  const { data: s, error, loading, reload, setData } = useApi('/api/settings')
  const [msg, setMsg] = useState('')
  async function put(body) {
    setMsg('')
    try { setData(await api.put('/api/settings', body)); setMsg('Сохранено') } catch (e) { setMsg(e.message) }
  }
  return (
    <Page title="Settings" subtitle="Подключение GitHub, состояние Ollama, выбор модели и промпта по умолчанию, автоматизация. Секреты в интерфейсе не вводятся и не хранятся в базе.">
      <Loading error={error} loading={loading && !s}>
        {s && <>
          {msg && <p className="text-sm text-slate-300">{msg}</p>}
          <div className="grid gap-4 lg:grid-cols-2">
            <Card title={<span className="flex items-center gap-2"><Github size={16} /> GitHub</span>} right={<button className="btn-ghost" onClick={reload}>Проверить</button>}>
              <dl className="space-y-2 text-sm">
                <div>Репозиторий: <Src href={s.github.repo}>{s.github.repo}</Src></div>
                <div>Токен: <Ok ok={s.github.token_configured}>{s.github.token_configured ? 'задан (переменная GH_TOKEN)' : 'не задан — публичный режим (60 запросов/час)'}</Ok></div>
                <div>Лимит API: {s.github.rate_limit.ok ? `${s.github.rate_limit.remaining} из ${s.github.rate_limit.limit}, сброс ${s.github.rate_limit.reset_utc?.slice(11, 16)} UTC` : s.github.rate_limit.error}</div>
              </dl>
              <p className="mt-3 text-xs text-slate-400">Токен задаётся только в файле <code>.env</code> (GH_TOKEN=…), который исключён из git, или в секретах репозитория для GitHub Actions. С токеном дополнительно читаются статусы доски GitHub Projects (In Progress / Blocked).</p>
            </Card>
            <Card title={<span className="flex items-center gap-2"><Server size={16} /> Ollama</span>} right={<button className="btn-ghost" onClick={reload}>Проверить</button>}>
              <dl className="space-y-2 text-sm">
                <div>Адрес: {s.ollama.url} — <Ok ok={s.ollama.ok}>{s.ollama.ok ? `работает, версия ${s.ollama.version}` : 'недоступна'}</Ok></div>
                <div>Модель: <select className="input inline-block w-auto" value={s.model} onChange={(e) => put({ model: e.target.value })}>{(s.ollama.models || [s.model]).map((m) => <option key={m}>{m}</option>)}</select>
                  {s.ollama.model_installed && <span className="ml-2 text-xs text-slate-400">digest {s.ollama.digest} · {s.ollama.details?.parameter_size} · {s.ollama.details?.quantization_level}</span>}</div>
                <div>Параметры: temperature {s.temperature}, seed {s.seed}</div>
                <div>Промпт по умолчанию: <select className="input inline-block w-auto" value={s.default_prompt} onChange={(e) => put({ default_prompt: e.target.value })}>{s.prompts.map((p) => <option key={p}>{p}</option>)}</select></div>
              </dl>
              {!s.ollama.ok && <p className="mt-2 text-xs text-amber-300">Запустите: <code>ollama serve</code> и <code>ollama pull qwen2.5:3b</code></p>}
            </Card>
            <Card title={<span className="flex items-center gap-2"><Workflow size={16} /> Автоматизация</span>}>
              <dl className="space-y-2 text-sm">
                <div>Workflow: <code>{s.automation.workflow}</code></div>
                <div>Расписание: {s.automation.schedule}</div>
                <div>Runner: GitHub-hosted (ubuntu-latest), Ollama и qwen2.5:3b устанавливаются в CI</div>
                <div>Токен: только встроенный <code>GITHUB_TOKEN</code>, права — чтение</div>
              </dl>
              <p className="mt-3 text-xs text-slate-400">Полный отчёт выводится на странице Summary запуска; Word, Markdown и JSON — в Artifacts (30 дней). Расписание и кнопка Run workflow работают после слияния PR #51 в main.</p>
            </Card>
            <Card title={<span className="flex items-center gap-2"><ShieldOff size={16} /> Данные, запрещённые к передаче модели</span>}>
              <ul className="max-h-80 space-y-2 overflow-auto text-xs">{s.forbidden.map((f) => <li key={f.category}><b className="text-slate-100">{f.category}</b> <span className="text-slate-500">({f.examples})</span><div className="text-slate-400">{f.reason}</div></li>)}</ul>
              <p className="mt-2 text-xs text-slate-400">Перед отправкой модели заголовки задач очищаются от секретов, персональных данных и фрагментов-инструкций (prompt injection).</p>
            </Card>
            {s.team && <Card title={<span className="flex items-center gap-2"><Users size={16} /> Команда ЛЗ 13</span>}>
              <p className="text-sm">Выполнили: {s.team.members.join(', ')} ({s.team.group})</p>
              <table className="tbl mt-3"><thead><tr><th>Роль</th><th>Участник</th></tr></thead>
                <tbody>{s.team.roles.map((r) => <tr key={r.role}><td>{r.role}</td><td>{r.person}</td></tr>)}</tbody></table>
              <p className="mt-2 text-xs text-slate-400">{s.team.scope}</p>
            </Card>}
            {s.review_status && <Card title="Статус проверки отчётов человеком">
              <ul className="space-y-2 text-sm text-slate-300">
                <li>{s.review_status.verdicts_source}</li>
                <li>{s.review_status.prompt_choice}</li>
                <li className="text-amber-200">{s.review_status.approval}</li>
              </ul>
            </Card>}
          </div>
        </>}
      </Loading>
    </Page>
  )
}
