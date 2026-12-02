import React, { useState } from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter, NavLink, Route, Routes } from 'react-router-dom'
import { LayoutDashboard, GitCompare, Target, Bug, Bot, ClipboardList, Timer, Settings as Cog, Menu, X, PawPrint } from 'lucide-react'
import './index.css'
import Overview from './pages/Overview'
import Sprints from './pages/Sprints'
import Quality from './pages/Quality'
import Defects from './pages/Defects'
import Reports from './pages/Reports'
import Journal from './pages/Journal'
import Savings from './pages/Savings'
import Settings from './pages/Settings'

const NAV = [
  ['/', 'Overview', LayoutDashboard, Overview],
  ['/sprints', 'Sprint Analysis', GitCompare, Sprints],
  ['/quality', 'Quality Metrics', Target, Quality],
  ['/defects', 'Defect Analysis', Bug, Defects],
  ['/reports', 'AI Reports', Bot, Reports],
  ['/journal', 'Error Journal', ClipboardList, Journal],
  ['/savings', 'Time Savings', Timer, Savings],
  ['/settings', 'Settings', Cog, Settings],
]

function Shell() {
  const [open, setOpen] = useState(false)
  const nav = (
    <nav className="space-y-1">
      {NAV.map(([to, label, Icon]) => (
        <NavLink key={to} to={to} end={to === '/'} onClick={() => setOpen(false)}
          className={({ isActive }) => `flex items-center gap-3 rounded-lg px-3 py-2 text-sm ${isActive ? 'bg-indigo-500/15 text-indigo-200' : 'text-slate-300 hover:bg-slate-800/70'}`}>
          <Icon size={17} /> {label}
        </NavLink>
      ))}
    </nav>
  )
  const brand = (
    <div className="mb-6 flex items-center gap-2 px-2">
      <div className="grid h-9 w-9 place-items-center rounded-xl bg-indigo-500/20 text-indigo-300"><PawPrint size={18} /></div>
      <div>
        <div className="text-sm font-semibold text-white">PetHome</div>
        <div className="text-xs text-slate-400">AI Quality Manager</div>
      </div>
    </div>
  )
  return (
    <div className="flex min-h-full">
      <aside className="sticky top-0 hidden h-screen w-60 shrink-0 border-r border-slate-800 bg-slate-950 p-4 lg:block">
        {brand}{nav}
        <p className="absolute bottom-4 left-4 right-4 text-[11px] leading-snug text-slate-500">Числа считает Python. Модель только формулирует текст. Каждый отчёт проверяет человек.</p>
      </aside>
      <div className="min-w-0 flex-1">
        <div className="sticky top-0 z-20 flex items-center justify-between border-b border-slate-800 bg-slate-950/90 px-4 py-3 backdrop-blur lg:hidden">
          <div className="flex items-center gap-2 text-sm font-semibold text-white"><PawPrint size={16} /> PetHome AI QM</div>
          <button className="btn-ghost" onClick={() => setOpen(!open)} aria-label="Меню">{open ? <X size={16} /> : <Menu size={16} />}</button>
        </div>
        {open && <div className="border-b border-slate-800 bg-slate-950 p-4 lg:hidden">{nav}</div>}
        <Routes>
          {NAV.map(([to, , , C]) => <Route key={to} path={to} element={<C />} />)}
        </Routes>
      </div>
    </div>
  )
}

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode><BrowserRouter><Shell /></BrowserRouter></React.StrictMode>,
)
