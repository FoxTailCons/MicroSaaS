import React, { useState, useEffect } from "react"
import { useParams, useNavigate } from "react-router-dom"
import { Button, Input, Select, Option, Card, Table, TableBody, TableRow, TableCell, Form } from "@/components/ui"

import "./Proposals.css"

const Proposals = () => {
  const navigate = useNavigate()
  const [proposals, setProposals] = useState([])
  const [newProposal, setNewProposal] = useState({
    title: "",
    client: "",
    value: 0,
    status: "pending",
  })

  useEffect(() => {
    fetch("/api/proposals")
      .then((res) => res.json())
      .then(setProposals)
      .catch(console.error)
  }, [])

  const createProposal = async (e) => {
    e.preventDefault()
    await fetch("/api/proposals", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(newProposal),
    })
    setNewProposal({
      title: "",
      client: "",
      value: 0,
      status: "pending",
    })
    fetch("/api/proposals").then(() => setProposals(prev => [...prev]))
  }

  return (
    <div className="p-6">
      <h2 className="text-xl font-bold mb-6">Gerenciar Propostas</h2>

      {/* Cadastrar Proposta */}
      <Card className="mb-6">
        <h3 className="font-semibold mb-4">Cadastrar Proposta</h3>
        <Form onSubmit={createProposal} className="space-y-4">
          <div>
            <label className="block text-sm font-medium">Título</label>
            <Input
              value={newProposal.title}
              onChange={(e) => setNewProposal({ ...newProposal, title: e.target.value })}
              required
            />
          </div>
          <div>
            <label className="block text-sm font-medium">Cliente</label>
            <Input
              value={newProposal.client}
              onChange={(e) => setNewProposal({ ...newProposal, client: e.target.value })}
              required
            />
          </div>
          <div>
            <label className="block text-sm font-medium">Valor (R$)</label>
            <Input
              type="number"
              value={newProposal.value}
              onChange={(e) => setNewProposal({ ...newProposal, value: parseFloat(e.target.value) })}
              min={0}
              step={10}
            />
          </div>
          <div>
            <label className="block text-sm font-medium">Status</label>
            <Select
              value={newProposal.status}
              onChange={(e) => setNewProposal({ ...newProposal, status: e.target.value })}
            >
              <option value="">Selecione o status</option>
              <option value="pending">Pendente</option>
              <option value="accepted">Aceita</option>
              <option value="rejected">Rejeitada</option>
            </Select>
          </div>
          <button type="submit" className="btn-primary">Criar Proposta</button>
        </Form>
      </Card>

      {/* Lista de Proostas */}
      <Card>
        <h3 className="font-semibold mb-4">Minhas Propostas</h3>
        {proposals.length === 0 ? (
          <p className="text-muted-foreground">Nenhuma proposta cadastrada</p>
        ) : (
          <Table>
            <TableBody>
              {proposals.map((proposal) => (
                <TableRow key={proposal.id}>
                  <TableCell>{proposal.title}</TableCell>
                  <TableCell>{proposal.client}</TableCell>
                  <TableCell>R$ {proposal.value.toFixed(2)}</TableCell>
                  <TableCell>{proposal.status}</TableCell>
                  <TableCell>
                    <button
                      className="text-sm text-red-600 hover:underline"
                      onClick={() => {
                        // TODO: excluir proposta
                      }}
                    >
                      Excluir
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

export default Proposals