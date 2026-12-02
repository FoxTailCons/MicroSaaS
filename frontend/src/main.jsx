import React from "react"
import ReactDOM from "react-dom/client"
import { BrowserRouter, Routes, Route } from "react-router-dom"
import AppShell from "./core/AppShell"
import Dashboard from "./modules/dashboard"
import Bookings from "./modules/bookings"
import Proposals from "./modules/proposals"
import PriceMonitor from "./modules/price-monitor"
import BioLinks from "./modules/bio-links"
import Testimonials from "./modules/testimonials"
import SheetCleaner from "./modules/sheet-cleaner"
import StatusPage from "./modules/status-page"
import Contracts from "./modules/contracts"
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