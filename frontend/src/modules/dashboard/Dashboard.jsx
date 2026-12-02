import React from "react"

const Dashboard = () => {
  return (
    <div className="p-6">
      <h2 className="text-xl font-bold">Dashboard</h2>
      <p className="text-muted-foreground">
        Bem-vindo ao Micro-SaaS Hub. Use o menu lateral para navegar entre os módulos.
      </p>
      <div className="grid grid-cols-1 gap-4 mt-6">
        <div className="bg-card p-4 rounded-lg">
          <h3 className="font-medium">Bookings</h3>
          <p className="text-2xl font-bold">0 this month</p>
        </div>
        <div className="bg-card p-4 rounded-lg">
          <h3 className="font-medium">Proposals</h3>
          <p className="text-2xl font-bold">0 this month</p>
        </div>
        <div className="bg-card p-4 rounded-lg">
          <h3 className="font-medium">Price Monitors</h3>
          <p className="text-2xl font-bold">0 ativos</p>
        </div>
      </div>
    </div>
  )
}

export default Dashboard