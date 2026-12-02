import React from "react"
import ReactDOM from "react-dom/client"
import { BrowserRouter, Routes, Route } from "react-router-dom"
import AppShell from "./core/AppShell.jsx"
import Dashboard from "./modules/dashboard/Dashboard.jsx"
import Bookings from "./modules/bookings/Bookings.jsx"
import Proposals from "./modules/proposals/Proposals.jsx"
import PriceMonitor from "./modules/price-monitor/PriceMonitor.jsx"
import BioLinks from "./modules/bio-links/BioLinks.jsx"
import Testimonials from "./modules/testimonials/Testimonials.jsx"
import SheetCleaner from "./modules/sheet-cleaner/SheetCleaner.jsx"
import StatusPage from "./modules/status-page/StatusPage.jsx"
import Contracts from "./modules/contracts/Contracts.jsx"
import "./index.css"

ReactDOM.createRoot(document.getElementById("root")).render(
  <BrowserRouter>
    <AppShell>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/bookings" element={<Bookings />} />
        <Route path="/proposals" element={<Proposals />} />
        <Route path="/price-monitor" element={<PriceMonitor />} />
        <Route path="/bio-links" element={<BioLinks />} />
        <Route path="/testimonials" element={<Testimonials />} />
        <Route path="/sheet-cleaner" element={<SheetCleaner />} />
        <Route path="/status-page" element={<StatusPage />} />
        <Route path="/contracts" element={<Contracts />} />
      </Routes>
    </AppShell>
  </BrowserRouter>,
)