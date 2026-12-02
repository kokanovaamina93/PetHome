import { useEffect, useState, useCallback } from 'react'
import { AlertTriangle, Loader2, ExternalLink } from 'lucide-react'
import { api, C } from '../api'

export function useApi(url, deps = []) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(true)
  const load = useCallback(() => {
    if (!url) return
    setLoading(true)
    api.get(url).then((d) => { setData(d); setError(null) }).catch((e) => setError(e.message)).finally(() => setLoading(false))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [url, ...deps])
  useEffect(() => { load() }, [load])
  return { data, error, loading, reload: load, setData }
}

export function Page({ title, subtitle, actions, children }) {
  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-8">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-white">{title}</h1>
          {subtitle && <p className="mt-1 max-w-3xl text-sm text-slate-400">{subtitle}</p>}
        </div>
        {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
      </header>
      {children}
    </div>
  )
}

export function Loading({ error, loading, children }) {
  if (error) return <div className="card flex items-center gap-2 text-rose-300"><AlertTriangle size={16} /> Ошибка: {error}</div>
  if (loading) return <div className="card flex items-center gap-2 text-slate-400"><Loader2 className="animate-spin" size={16} /> Загрузка…</div>
  return children
}

export function Kpi({ label, value, sub, icon: Icon, tone }) {
  const toneCls = tone === 'good' ? 'text-emerald-300' : tone === 'bad' ? 'text-rose-300' : 'text-white'
  return (
    <div className="card">
      <div className="flex items-center justify-between text-xs font-medium uppercase tracking-wide text-slate-400">
        {label}
        {Icon && <Icon size={16} className="text-slate-500" />}
      </div>
      <div className={`mt-2 text-3xl font-semibold tabular-nums ${toneCls}`}>{value}</div>
      {sub && <div className="mt-1 text-xs text-slate-400">{sub}</div>}
    </div>
  )
}

export function Card({ title, right, children, className = '' }) {
  return (
    <section className={`card ${className}`}>
      {(title || right) && (
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-sm font-semibold text-slate-100">{title}</h2>
          {right}
        </div>
      )}
      {children}
    </section>
  )
}

export function Src({ href, children }) {
  if (!href) return null
  const isUrl = href.startsWith('http')
  return isUrl ? (
    <a href={href} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-xs">
      {children || 'источник'} <ExternalLink size={12} />
    </a>
  ) : <span className="text-xs text-slate-400" title={href}>{children || href}</span>
}

export function Verdict({ v }) {
  const m = {
    pending: ['не проверено', 'bg-slate-700 text-slate-200'],
    correct: ['✓ верно', 'bg-emerald-900/60 text-emerald-200'],
    semantic: ['✕ смысловая', 'bg-rose-900/60 text-rose-200'],
    stylistic: ['△ стилистическая', 'bg-amber-900/60 text-amber-200'],
  }[v] || [v, 'bg-slate-700']
  return <span className={`chip ${m[1]}`}>{m[0]}</span>
}

export function ChartTip({ active, payload, label, unit = '' }) {
  if (!active || !payload?.length) return null
  return (
    <div className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs shadow-lg">
      <div className="mb-1 font-medium text-slate-100">{label}</div>
      {payload.map((p) => (
        <div key={p.dataKey} className="flex items-center gap-2 text-slate-300">
          <span className="inline-block h-2 w-2 rounded-full" style={{ background: p.color || p.fill }} />
          {p.name}: <span className="font-medium text-white tabular-nums">{p.value ?? 'нет данных'}{p.value != null ? unit : ''}</span>
        </div>
      ))}
    </div>
  )
}

export const axisProps = { stroke: C.axis, tick: { fill: C.axis, fontSize: 11 }, tickLine: false, axisLine: { stroke: C.grid } }

export function Tabs({ value, onChange, items }) {
  return (
    <div className="inline-flex rounded-lg border border-slate-800 bg-slate-900 p-1">
      {items.map(([k, l]) => (
        <button key={k} onClick={() => onChange(k)}
          className={`rounded-md px-3 py-1.5 text-sm ${value === k ? 'bg-indigo-500 text-white' : 'text-slate-300 hover:bg-slate-800'}`}>{l}</button>
      ))}
    </div>
  )
}

export function download(url) {
  const a = document.createElement('a')
  a.href = url
  a.click()
}
