import { useState } from 'react'
import { CheckCircle2, Github, Server, ShieldOff, XCircle, Workflow } from 'lucide-react'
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
                <div>Runner: <select className="input inline-block w-auto" value={s.automation.runner} onChange={(e) => put({ runner: e.target.value })}>
                  <option value="github-hosted">GitHub-hosted (Ollama ставится в CI)</option><option value="self-hosted">Self-hosted (MacBook с локальной Ollama)</option></select></div>
              </dl>
              <p className="mt-3 text-xs text-slate-400">GitHub-hosted runner не видит Ollama на MacBook, поэтому workflow сам устанавливает Ollama и скачивает qwen2.5:3b в CI. Вариант self-hosted описан в README (метка runner <code>pethome-ollama</code>). Выбор здесь — для документации команды; в workflow он задаётся переменной репозитория <code>RUNNER</code>.</p>
            </Card>
            <Card title={<span className="flex items-center gap-2"><ShieldOff size={16} /> Данные, запрещённые к передаче модели</span>}>
              <ul className="max-h-80 space-y-2 overflow-auto text-xs">{s.forbidden.map((f) => <li key={f.category}><b className="text-slate-100">{f.category}</b> <span className="text-slate-500">({f.examples})</span><div className="text-slate-400">{f.reason}</div></li>)}</ul>
              <p className="mt-2 text-xs text-slate-400">Перед отправкой модели заголовки задач очищаются от секретов, персональных данных и фрагментов-инструкций (prompt injection).</p>
            </Card>
          </div>
        </>}
      </Loading>
    </Page>
  )
}
