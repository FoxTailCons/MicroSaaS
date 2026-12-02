import React, { useState, useEffect } from "react"
import { useParams, useNavigate } from "react-router-dom"
import { Button, Input, Card, Table, TableBody, TableRow, TableCell, Form } from "@/components/ui"

import "./Contracts.css"

const Contracts = () => {
  const navigate = useNavigate()
  [contracts, setContracts] = useState([])
  [newContract, setNewContract] = useState({
    title: "",
    client: "",
    value: 0,
    status: "draft",
  })

  useEffect(() => {
    fetch("/api/contracts")
      .then((res) => res.json())
      .then(setContracts)
      .catch(console.error)
  }, [])

  const createContract = async (e) => {
    e.preventDefault()
    await fetch("/api/contracts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(newContract),
    })
    setNewContract({
      title: "",
      client: "",
      value: 0,
      status: "draft",
    })
    fetch("/api/contracts").then(() => setContracts(prev => [...prev]))
  }

  return (
    <div className="p-6">
      <h2 className="text-xl font-bold mb-6">Contratos</h2>

      {/* Cadastrar Contrato */}
      <Card className="mb-6">
        <h3 className="font-semibold mb-4">Novo Contrato</h3>
        <Form onSubmit={createContract} className="space-y-4">
          <div>
            <label className="block text-sm font-medium">Título</label>
            <Input
              value={newContract.title}
              onChange={(e) => setNewContract({ ...newContract, title: e.target.value })}
              required
            />
          </div>
          <div>
            <label className="block text-sm font-medium">Cliente</label>
            <Input
              value={newContract.client}
              onChange={(e) => setNewContract({ ...newContract, client: e.target.value })}
              required
            />
          </div>
          <div>
            <label className="block text-sm font-medium">Valor (R$)</label>
            <Input
              type="number"
              value={newContract.value}
              onChange={(e) => setNewContract({ ...newContract, value: parseFloat(e.target.value) })}
              min={0}
              step={10}
            />
          </div>
          <div>
            <label className="block text-sm font-medium">Status</label>
            <Select
              value={newContract.status}
              onChange={(e) => setNewContract({ ...newContract, status: e.target.value })}
            >
              <option value="">Selecione o status</option>
              <option value="draft">Rascunho</option>
              <option value="active">Ativo</option>
              <option value="expired">Expirado</option>
              <option value="terminated">Terminado</option>
            </Select>
          </div>
          <button type="submit" className="btn-primary">Criar Contrato</button>
        </Form>
      </Card>

      {/* Lista de Contratos */}
      <Card>
        <h3 className="font-semibold mb-4">Meus Contratos</h3>
        {contracts.length === 0 ? (
          <p className="text-muted-foreground">Nenhum contrato cadastrado</p>
        ) : (
          <Table>
            <TableBody>
              {contracts.map((contract) => (
                <TableRow key={contract.id}>
                  <TableCell>{contract.title}</TableCell>
                  <TableCell>{contract.client}</TableCell>
                  <TableCell>R$ {contract.value.toFixed(2)}</TableCell>
                  <TableCell>{contract.status}</TableCell>
                  <TableCell>
                    <button
                      className="text-sm text-red-600 hover:underline"
                      onClick={() => {
                        // TODO: excluir contrato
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

export default Contracts