import { useState } from "react"
import { NavLink } from "react-router-dom"

const navigation = [
  { to: "/", label: "Dashboard", end: true },
  { to: "/bookings", label: "Agendamentos" },
  { to: "/proposals", label: "Propostas" },
  { to: "/price-monitor", label: "Monitor de Preços" },
  { to: "/bio-links", label: "Links na Bio" },
  { to: "/testimonials", label: "Depoimentos" },
  { to: "/sheet-cleaner", label: "Limpar Planilhas" },
  { to: "/status-page", label: "Status Page" },
  { to: "/contracts", label: "Contratos" },
]

function AppShell({ children }) {
  const [menuOpen, setMenuOpen] = useState(false)

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="flex items-center justify-between border-b border-slate-200 bg-white px-5 py-4">
        <NavLink to="/" className="text-lg font-bold no-underline">
          Micro-SaaS Hub
        </NavLink>
        <button
          type="button"
          className="rounded-md border border-slate-300 px-3 py-2 text-sm font-medium md:hidden"
          aria-expanded={menuOpen}
          aria-controls="primary-navigation"
          onClick={() => setMenuOpen((open) => !open)}
        >
          {menuOpen ? "Fechar menu" : "Menu"}
        </button>
      </header>

      <div className="mx-auto max-w-7xl md:flex">
        <nav
          id="primary-navigation"
          aria-label="Navegação principal"
          className={`${menuOpen ? "block" : "hidden"} border-b border-slate-200 bg-white p-3 md:block md:w-60 md:shrink-0 md:border-b-0 md:border-r`}
        >
          <div className="flex flex-col gap-1">
            {navigation.map(({ to, label, end }) => (
              <NavLink
                key={to}
                to={to}
                end={end}
                onClick={() => setMenuOpen(false)}
                className={({ isActive }) =>
                  `rounded-md px-3 py-2 text-sm font-medium no-underline ${
                    isActive
                      ? "bg-blue-600 text-white"
                      : "text-slate-700 hover:bg-slate-100"
                  }`
                }
              >
                {label}
              </NavLink>
            ))}
          </div>
        </nav>

        <main className="min-w-0 flex-1 p-4 md:p-8">{children}</main>
      </div>
    </div>
  )
}

export default AppShell
