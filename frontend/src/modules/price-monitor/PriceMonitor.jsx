import React, { useState, useEffect } from "react"
import { useParams, useNavigate } from "react-router-dom"
import { Button, Input, Card, Table, TableBody, TableRow, TableCell, Form } from "@/components/ui"

import "./PriceMonitor.css"

const PriceMonitor = () => {
  const navigate = useNavigate()
  [priceMonitors, setPriceMonitors] = useState([])
  [newMonitor, setNewMonitor] = useState({
    name: "",
    url: "",
    target_price: 0,
    current_price: 0,
  })

  useEffect(() => {
    fetch("/api/price-monitor")
      .then((res) => res.json())
      .then(setPriceMonitors)
      .catch(console.error)
  }, [])

  const createMonitor = async (e) => {
    e.preventDefault()
    await fetch("/api/price-monitor", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(newMonitor),
    })
    setNewMonitor({
      name: "",
      url: "",
      target_price: 0,
      current_price: 0,
    })
    fetch("/api/price-monitor").then(() => setPriceMonitors(prev => [...prev]))
  }

  return (
    <div className="p-6">
      <h2 className="text-xl font-bold mb-6">Monitor de Preços</h2>

      {/* Cadastrar Monitoramento */}
      <Card className="mb-6">
        <h3 className="font-semibold mb-4">Novo Monitoramento</h3>
        <Form onSubmit={createMonitor} className="space-y-4">
          <div>
            <label className="block text-sm font-medium">Nome</label>
            <Input
              value={newMonitor.name}
              onChange={(e) => setNewMonitor({ ...newMonitor, name: e.target.value })}
              required
            />
          </div>
          <div>
            <label className="block text-sm font-medium">URL do Produto</label>
            <Input
              value={newMonitor.url}
              onChange={(e) => setNewMonitor({ ...newMonitor, url: e.target.value })}
              required
            />
          </div>
          <div>
            <label className="block text-sm font-medium">Preço Alvo (R$)</label>
            <Input
              type="number"
              value={newMonitor.target_price}
              onChange={(e) => setNewMonitor({ ...newMonitor, target_price: parseFloat(e.target.value) })}
              min={0}
              step={10}
            />
          </div>
          <div>
            <label className="block text-sm font-medium">Preço Atual (R$)</label>
            <Input
              type="number"
              value={newMonitor.current_price}
              onChange={(e) => setNewMonitor({ ...newMonitor, current_price: parseFloat(e.target.value) }))
              min={0}
              step={10}
            />
          </div>
          <button type="submit" className="btn-primary">Adicionar Monitor</button>
        </Form>
      </Card>

      {/* Lista de Monitores */}
      <Card>
        <h3 className="font-semibold mb-4">Monitores Ativos</h3>
        {priceMonitors.length === 0 ? (
          <p className="text-muted-foreground">Nenhum monitor cadastrado</p>
        ) : (
          <Table>
            <TableBody>
              {priceMonitors.map((monitor) => (
                <TableRow key={monitor.id}>
                  <TableCell>{monitor.name}</TableCell>
                  <TableCell>{monitor.url}</TableCell>
                  <TableCell>R$ {monitor.target_price.toFixed(2)}</TableCell>
                  <TableCell>R$ {monitor.current_price.toFixed(2)}</TableCell>
                  <TableCell>
                    <button
                      className="text-sm text-red-600 hover:underline"
                      onClick={() => {
                        // TODO: remover monitor
                      }}
                    >
                      Remover
                    </button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </Card>
    </div>
  )
}

export default PriceMonitor