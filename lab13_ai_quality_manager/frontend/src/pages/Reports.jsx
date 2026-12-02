import { useEffect, useRef, useState } from 'react'
import { Bot, CheckCircle2, Download, Pause, Play, Save, ShieldCheck, Trash2, Wand2 } from 'lucide-react'
import { api, pollJob } from '../api'
import { Card, Loading, Page, Src, Verdict, download, useApi } from '../components/ui'

function useStopwatch() {
  const [running, setRunning] = useState(false)
  const [sec, setSec] = useState(0)
  const ref = useRef()
  useEffect(() => {
    if (running) ref.current = setInterval(() => setSec((s) => s + 1), 1000)
    return () => clearInterval(ref.current)
  }, [running])
  return { running, sec, start: () => setRunning(true), stop: () => setRunning(false), reset: () => setSec(0) }
}
const mmss = (s) => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(Math.round(s % 60)).padStart(2, '0')}`

function Timer({ kind, label, rid, onSaved }) {
  const sw = useStopwatch()
  async function save() {
    sw.stop()
    if (sw.sec > 0) { await api.post(`/api/reports/${rid}/time`, { kind, seconds: sw.sec }); sw.reset(); onSaved() }
  }
  return (
    <div className="flex items-center gap-2 rounded-lg border border-slate-800 px-3 py-2 text-sm">
      <span className="text-slate-400">{label}</span>
      <span className="w-12 font-mono tabular-nums text-white">{mmss(sw.sec)}</span>
      {sw.running ? <button className="btn-ghost px-2 py-1" onClick={sw.stop}><Pause size={14} /></button>
        : <button className="btn-ghost px-2 py-1" onClick={sw.start}><Play size={14} /></button>}
      <button className="btn-ghost px-2 py-1" onClick={save} disabled={!sw.sec}>Записать</button>
    </div>
  )
}

export default function Reports() {
  const periods = useApi('/api/periods')
  const list = useApi('/api/reports')
  const settings = useApi('/api/settings')
  const [periodId, setPeriodId] = useState('S2')
  const [custom, setCustom] = useState({ start: '', end: '' })
  const [version, setVersion] = useState('V1')
  const [sel, setSel] = useState(null)
  const [busy, setBusy] = useState('')
  const [err, setErr] = useState('')
  const factsUrl = periodId === 'custom' ? (custom.start && custom.end ? `/api/facts?start=${custom.start}&end=${custom.end}` : null) : `/api/facts?period_id=${periodId}`
  const facts = useApi(factsUrl, [factsUrl])
  const rep = useApi(sel ? `/api/reports/${sel}` : null, [sel])
  const [draft, setDraft] = useState('')
  const [reviewer, setReviewer] = useState('')

  useEffect(() => { if (settings.data?.default_prompt) setVersion(settings.data.default_prompt) }, [settings.data])
  useEffect(() => { if (rep.data) setDraft(rep.data.draft_text) }, [rep.data])
  useEffect(() => { if (!sel && list.data?.length) setSel(list.data[0].id) }, [list.data, sel])

  async function generate() {
    setErr(''); setBusy('Генерация в Ollama… (обычно 20–40 с)')
    try {
      const body = periodId === 'custom' ? { start: custom.start, end: custom.end, prompt_version: version } : { period_id: periodId, prompt_version: version }
      const j = await api.post('/api/reports/generate', body)
      const res = await pollJob(j.job_id)
      if (res.state === 'error') throw new Error(res.error)
      list.reload(); setSel(res.report_id)
    } catch (e) { setErr(e.message) } finally { setBusy('') }
  }
  async function saveDraft() { await api.put(`/api/reports/${sel}/draft`, { draft_text: draft }); rep.reload() }
  async function approve() {
    setErr('')
    try { await saveDraft(); await api.post(`/api/reports/${sel}/approve`, { reviewer }); rep.reload(); list.reload() } catch (e) { setErr(e.message) }
  }
  async function del() { try { await api.del(`/api/reports/${sel}`); setSel(null); list.reload() } catch (e) { setErr(e.message) } }

  const r = rep.data
  return (
    <Page title="AI Reports" subtitle="Выбор периода → факты (считает Python) → черновик (формулирует модель) → проверка каждого утверждения → утверждение человеком → экспорт в Word.">
      <div className="grid gap-4 lg:grid-cols-3">
        <Card title="1. Период и промпт" className="lg:col-span-1">
          <label className="label">Период</label>
          <select className="input mb-3" value={periodId} onChange={(e) => setPeriodId(e.target.value)}>
            {periods.data?.periods.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}
            {periods.data && <option value="WEEK">{periods.data.week.title} (текущая)</option>}
            <option value="custom">Произвольный период…</option>
          </select>
          {periodId === 'custom' && <div className="mb-3 grid grid-cols-2 gap-2">
            <input type="date" className="input" value={custom.start} onChange={(e) => setCustom({ ...custom, start: e.target.value })} />
            <input type="date" className="input" value={custom.end} onChange={(e) => setCustom({ ...custom, end: e.target.value })} />
          </div>}
          <label className="label">Версия промпта</label>
          <select className="input mb-4" value={version} onChange={(e) => setVersion(e.target.value)}>
            {settings.data?.prompts.map((p) => <option key={p}>{p}</option>)}
          </select>
          <button className="btn-primary w-full justify-center" onClick={generate} disabled={!!busy || (periodId === 'custom' && !(custom.start && custom.end))}><Wand2 size={15} /> Сгенерировать черновик</button>
          {busy && <p className="mt-2 text-xs text-indigo-300">{busy}</p>}
          {err && <p className="mt-2 text-xs text-rose-300">{err}</p>}
          <p className="mt-3 text-xs text-slate-500">Модель: {settings.data?.model} · Ollama {settings.data?.ollama?.ok ? 'доступна' : 'недоступна'}</p>
        </Card>
        <Card title="2. Факты, которые получит модель" className="lg:col-span-2">
          <Loading error={facts.error} loading={facts.loading && !facts.data}>
            {facts.data && <div className="max-h-80 overflow-auto">
              {facts.data.injection_hits?.length > 0 && <p className="mb-2 text-xs text-amber-300">Отфильтровано подозрительных фрагментов в заголовках: {facts.data.injection_hits.length}</p>}
              <table className="tbl"><thead><tr><th>ID</th><th>Показатель</th><th>Значение</th><th>Источник</th></tr></thead>
                <tbody>{facts.data.facts.map((f) => <tr key={f.id}><td className="text-xs">{f.id}</td><td className="text-xs">{f.label}{f.note && <div className="text-slate-500">{f.note}</div>}</td><td className={`tabular-nums ${f.value === 'нет данных' ? 'text-amber-300' : 'text-white'}`}>{String(f.value)} <span className="text-xs text-slate-500">{f.unit}</span></td><td><Src href={f.source} /></td></tr>)}</tbody></table>
            </div>}
          </Loading>
        </Card>
      </div>

      <Card title="3. Черновики" right={<span className="text-xs text-slate-400">{list.data?.length ?? 0} отчётов</span>}>
        <div className="flex flex-wrap gap-2">
          {list.data?.map((x) => (
            <button key={x.id} onClick={() => setSel(x.id)} className={`rounded-lg border px-3 py-2 text-left text-xs ${sel === x.id ? 'border-indigo-400 bg-indigo-500/10' : 'border-slate-800 hover:bg-slate-800/50'}`}>
              <div className="font-medium text-slate-100">№{x.id} · {x.period_id} · {x.prompt_version}{x.experiment ? ' · эксперимент' : ''}</div>
              <div className="text-slate-400">{x.status === 'approved' ? `утверждён: ${x.reviewer}` : 'черновик'} · ошибок {x.stats.semantic + x.stats.stylistic}/{x.stats.claims}</div>
            </button>))}
        </div>
      </Card>

      {r && <div className="grid gap-4 xl:grid-cols-2">
        <Card title={`Отчёт №${r.id}: ${r.period.title} · ${r.prompt_version}`} right={
          <div className="flex gap-2">
            <button className="btn-ghost" onClick={() => download(`/api/reports/${r.id}/docx`)}><Download size={14} /> Word</button>
            {!r.experiment && r.status !== 'approved' && <button className="btn-ghost" onClick={del}><Trash2 size={14} /></button>}
          </div>}>
          <p className="mb-2 text-xs text-slate-400"><Bot size={12} className="inline" /> {r.model} ({r.model_digest}) · temperature {r.temperature} · seed {r.seed} · генерация {r.gen_seconds} с · {r.word_count} слов</p>
          <textarea className="input h-96 font-mono text-xs" value={draft} onChange={(e) => setDraft(e.target.value)} disabled={r.status === 'approved'} />
          <div className="mt-3 flex flex-wrap gap-2">
            <button className="btn-ghost" onClick={saveDraft} disabled={r.status === 'approved' || draft === r.draft_text}><Save size={14} /> Сохранить правку</button>
            {r.status !== 'approved' && <>
              <Timer kind="review" label="Проверка" rid={r.id} onSaved={rep.reload} />
              <Timer kind="fix" label="Правка" rid={r.id} onSaved={rep.reload} />
            </>}
          </div>
          <p className="mt-2 text-xs text-slate-400">Записано: проверка {Math.round(r.review_seconds / 6) / 10} мин, правка {Math.round(r.fix_seconds / 6) / 10} мин.</p>
          <div className={`mt-4 rounded-lg border p-3 text-xs ${r.status === 'approved' ? 'border-emerald-800 bg-emerald-950/40 text-emerald-200' : 'border-amber-800 bg-amber-950/30 text-amber-200'}`}>{r.disclosure}</div>
        </Card>
        <Card title="4. Проверка утверждений и утверждение" right={<span className="text-xs text-slate-400">проверено {r.stats.checked}/{r.stats.claims}</span>}>
          <div className="max-h-[28rem] space-y-2 overflow-auto pr-1">
            {r.claims.map((c) => (
              <div key={c.id} className="rounded-lg border border-slate-800 p-2 text-xs">
                <div className="flex items-start justify-between gap-2"><span className="text-slate-200">{c.idx}. {c.text}</span><Verdict v={c.verdict} /></div>
                {c.auto_flags.length > 0 && <div className="mt-1 text-amber-300">⚑ {c.auto_flags.join('; ')}</div>}
                {c.verdict !== 'correct' && c.actual && <div className="mt-1 text-slate-400">Факт: {c.actual}</div>}
              </div>))}
            {r.issues.map((i) => <div key={i.id} className="rounded-lg border border-amber-900 p-2 text-xs text-amber-200">Отчёт целиком: {i.error_type} — {i.description}</div>)}
          </div>
          <p className="mt-2 text-xs text-slate-400">Вердикты по утверждениям ставятся на странице Error Journal. Утвердить можно только после проверки всех утверждений.</p>
          {r.status === 'approved' ? (
            <div className="mt-3 flex items-center gap-2 text-sm text-emerald-300"><CheckCircle2 size={16} /> Утверждён: {r.reviewer}, {r.approved_at?.slice(0, 10)}</div>
          ) : (
            <div className="mt-3 flex flex-wrap gap-2">
              <input className="input flex-1" placeholder="Имя проверяющего (человек)" value={reviewer} onChange={(e) => setReviewer(e.target.value)} />
              <button className="btn-primary" onClick={approve} disabled={reviewer.trim().length < 2 || r.stats.pending > 0}><ShieldCheck size={15} /> Подтвердить</button>
            </div>)}
        </Card>
      </div>}
    </Page>
  )
}
