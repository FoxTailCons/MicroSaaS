import React, { useState, useEffect } from "react"
import {
  NavLink,
  useOutlet,
  useLinkNavigator,
} from "react-router-dom"
import { Menu, Icon, Drawer } from "semantic-ui-react"
import { LuciaIcon, HomeIcon, SettingsIcon, UserIcon, BoxIcon, LayoutIcon, GridIcon } from "lucide-react"
import clsx from "clsx"

import "./base.css"

const AppShell = () => {
  const [open, setOpen] = useState(false)
  const [metrics, setMetrics] = useState({
    bookings: 0,
    proposals: 0,
    monitors: 0,
    bio_links: 0,
    testimonials: 0,
    sheets: 0,
    status: 0,
    contracts: 0,
  })

  useEffect(() => {
    // Fetch metrics from API
    fetch("/api/health")
      .then((res) => res.json())
      .then((data) => setMetrics(prev => ({ ...prev, health: data.status })))
  }, [])

  return (
    <div className="min-h-screen bg-background">
      {/* Sidebar */}
      <Drawer
        open={open}
        side="left"
        overlay={true}
        visible={open}
        onClose={() => setOpen(false)}
      >
        <Drawer.Header>
          <div className="flex items-center justify-between p-4 border-b">
            <h2 className="text-xl font-bold">Micro-SaaS Hub</h2>
            <button onClick={() => setOpen(false)} className="p-1">
              <LuciaIcon className="text-red-500" />
            </button>
          </div>
        </Drawer.Header>
        <Drawer.Content>
          <nav className="flex flex-col space-y-2 p-4">
            <NavLink
              to="/"
              exact
              className={({ isActive }) =>
                clsx(
                  "flex items-center rounded-md px-3 py-2 text-sm font-medium transition-colors",
                  isActive ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:bg-muted"
                )
              }
            >
              <HomeIcon className="mr-2 h-4 w-4" />
              Dashboard
            </NavLink>

            <NavLink
              to="/bookings"
              className={({ isActive }) =>
                clsx(
                  "flex items-center rounded-md px-3 py-2 text-sm font-medium transition-colors",
                  isActive ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:bg-muted"
                )
              }
            >
              <LayoutIcon className="mr-2 h-4 w-4" />
              Agendamentos
            </NavLink>

            <NavLink
              to="/proposals"
              className={({ isActive }) =>
                clsx(
                  "flex items-center rounded-md px-3 py-2 text-sm font-medium transition-colors",
                  isActive ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:bg-muted"
                )
              }
            >
              <BoxIcon className="mr-2 h-4 w-4" />
              Propostas
            </NavLink>

            <NavLink
              to="/price-monitor"
              className={({ isActive }) =>
                clsx(
                  "flex items-center rounded-md px-3 py-2 text-sm font-medium transition-colors",
                  isActive ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:bg-muted"
                )
              }
            >
              <GridIcon className="mr-2 h-4 w-4" />
              Monitor de Preços
            </NavLink>

            <NavLink
              to="/bio-links"
              className={({ isActive }) =>
                clsx(
                  "flex items-center rounded-md px-3 py-2 text-sm font-medium transition-colors",
                  isActive ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:bg-muted"
                )
              }
            >
              <UserIcon className="mr-2 h-4 w-4" />
              Links na Bio
            </NavLink>

            <NavLink
              to="/testimonials"
              className={({ isActive }) =>
                clsx(
                  "flex items-center rounded-md px-3 py-2 text-sm font-medium transition-colors",
                  isActive ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:bg-muted"
                )
              }
            >
              <UserIcon className="mr-2 h-4 w-4" />
              depoimentos
            </NavLink>

            <NavLink
              to="/sheet-cleaner"
              className={({ isActive }) =>
                clsx(
                  "flex items-center rounded-md px-3 py-2 text-sm font-medium transition-colors",
                  isActive ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:bg-muted"
                )
              }
            >
              <BoxIcon className="mr-2 h-4 w-4" />
              Limpar Planilhas
            </NavLink>

            <NavLink
              to="/status-page"
              className={({ isActive }) =>
                clsx(
                  "flex items-center rounded-md px-3 py-2 text-sm font-medium transition-colors",
                  isActive ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:bg-muted"
                )
              }
            >
              <LayoutIcon className="mr-2 h-4 w-4" />
              Status Page
            </NavLink>

            <NavLink
              to="/contracts"
              className={({ isActive }) =>
                clsx(
                  "flex items-center rounded-md px-3 py-2 text-sm font-medium transition-colors",
                  isActive ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:bg-muted"
                )
              }
            >
              <SettingsIcon className="mr-2 h-4 w-4" />
              Contratos
            </NavLink>
          </nav>
        </Drawer.Content>
      </Drawer>

      {/* Main content */}
      <div className="p-6 flex-1">
        <div className="flex items-center justify-between mb-4">
          <h1 className="text-2xl font-bold">Micro-SaaS Hub</h1>
          <button
            onClick={() => setOpen(true)}
            className="bg-primary text-primary-foreground rounded-md px-4 py-2 text-sm font-medium hover:opacity-90"
          >
            Menu
          </button>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Dashboard metrics cards */}
          <div className="lg:col-span-2 space-y-4">
            <div className="bg-card p-6 rounded-xl shadow">
              <h3 className="font-medium mb-2">Bookings this month</h3>
              <p className="text-3xl font-bold">{metrics.bookings}</p>
            </div>
            <div className="bg-card p-6 rounded-xl shadow">
              <h3 className="font-medium mb-2">Proposals this month</h3>
              <p className="text-3xl font-bold">{metrics.proposals}</p>
            </div>
            <div className="bg-card p-6 rounded-xl shadow">
              <h3 className="font-medium mb-2">Price monitors</h3>
              <p className="text-3xl font-bold">{metrics.monitors}</p>
            </div>
          </div>

          <div className="space-y-4">
            <div className="bg-card p-6 rounded-xl shadow">
              <h3 className="font-medium mb-2">Bio links</h3>
              <p className="text-3xl font-bold">{metrics.bio_links}</p>
            </div>
            <div className="bg-card p-6 rounded-xl shadow">
              <h3 className="font-medium mb-2">Testimonials</h3>
              <p className="text-3xl font-bold">{metrics.testimonials}</p>
            </div>
            <div className="bg-card p-6 rounded-xl shadow">
              <h3 className="font-medium mb-2">Sheets cleaned</h3>
              <p className="text-3xl font-bold">{metrics.sheets}</p>
            </div>
            <div className="bg-card p-6 rounded-xl shadow">
              <h3 className="font-medium mb-2">Contracts</h3>
              <p className="text-3xl font-bold">{metrics.contracts}</p>
            </div>
          </div>
        </div>

        <div className="mt-8 pt-8 border-t">
          <h2 className="font-semibold mb-4">Workspace Settings</h2>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium mb-2">Brand Color</label>
              <input
                type="color"
                defaultValue="#3B82F6"
                className="bg-muted p-2 rounded border"
                onChange={(e) => {
                  // TODO: Update workspace brand color
                }}
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-2">Logo URL</label>
              <input
                type="text"
                placeholder="https://exemplo.com/logo.png"
                className="bg-muted p-2 rounded border w-full"
                onChange={(e) => {
                  // TODO: Update workspace logo
                }}
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default AppShell