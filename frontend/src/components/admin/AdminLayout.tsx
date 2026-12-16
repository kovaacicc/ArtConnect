import { useEffect, useState } from 'react'
import { NavLink, Navigate, Outlet, useNavigate } from 'react-router-dom'
import {
  ChartColumn, House, LayoutDashboard, LogOut, Moon, Palette, Settings, Sparkles, Sun, Users,
} from 'lucide-react'
import Logo from '../Logo'
import '../../styles/artist.css'
import '../../styles/admin.css'
import { getMe, logout, type User } from '../../services/auth'
import { Loading } from '../artist/ui'

const NAV = [
  { to: '/administrator', label: 'Pregled', icon: <LayoutDashboard size={20} />, end: true },
  { to: '/administrator/korisnici', label: 'Korisnici', icon: <Users size={20} /> },
  { to: '/administrator/prilike', label: 'Prilike', icon: <Sparkles size={20} /> },
  { to: '/administrator/djela', label: 'Djela', icon: <Palette size={20} /> },
  { to: '/administrator/sifrarnici', label: 'Postavke', icon: <Settings size={20} /> },
  { to: '/administrator/izvjesca', label: 'Izvješća', icon: <ChartColumn size={20} /> },
  { to: '/', label: 'Početna', icon: <House size={20} />, end: true },
]

export default function AdminLayout() {
  const [user, setUser] = useState<User | null | undefined>(undefined)
  const [light, setLight] = useState(document.documentElement.dataset.theme === 'light')
  const navigate = useNavigate()

  useEffect(() => {
    getMe().then(setUser).catch(() => setUser(null))
  }, [])

  if (user === undefined) return <Loading />
  // Samo administrator smije ovdje; ostali (i neprijavljeni) idu na početnu.
  if (user === null || user.role !== 'admin') return <Navigate to="/" replace />

  const toggleTheme = () => {
    const next = light ? 'dark' : 'light'
    if (next === 'light') document.documentElement.dataset.theme = 'light'
    else delete document.documentElement.dataset.theme
    try { localStorage.setItem('theme', next) } catch { /* ignore */ }
    setLight(!light)
  }

  const handleLogout = async () => {
    await logout().catch(() => {})
    navigate('/', { replace: true })
  }

  return (
    <div className="ac ac-shell">
      <aside className="ac-side">
        <div className="ac-brand"><Logo size={34} /><span>ArtConnect</span></div>
        <nav className="ac-nav" aria-label="Administracija">
          {NAV.map((n) => (
            <NavLink key={n.to} to={n.to} end={n.end} className={({ isActive }) => (isActive ? 'is-active' : '')}>
              {n.icon}<span>{n.label}</span>
            </NavLink>
          ))}
        </nav>
        <button className="ac-icon-btn ac-theme" onClick={toggleTheme} aria-label="Promijeni temu">
          {light ? <Moon size={20} /> : <Sun size={20} />}
        </button>
      </aside>

      <main className="ac-main">
        <div className="ac-top-bar">
          <button type="button" className="ac-logout-btn" onClick={handleLogout}>
            <LogOut size={18} />Odjava
          </button>
        </div>
        <Outlet />
      </main>
    </div>
  )
}
