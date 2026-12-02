import React, { useState, useEffect } from "react"
import { useParams, useNavigate } from "react-router-dom"
import { Button, Input, Card, Table, TableBody, TableRow, TableCell, Form } from "@/components/ui"

import "./SheetCleaner.css"

const SheetCleaner = () => {
  const navigate = useNavigate()
  [sheets, setSheets] = useState([])
  [newSheet, setNewSheet] = useState({
    name: "",
    rows: 0,
    cols: 0,
    cells: JSON.stringify({}),
  })

  useEffect(() => {
    fetch("/api/sheet-cleaner")
      .then((res) => res.json())
      .then(setSheets)
      .catch(console.error)
  }, [])

  const createSheet = async (e) => {
    e.preventDefault()
    await fetch("/api/sheet-cleaner", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(newSheet),
    })
    setNewSheet({
      name: "",
      rows: 0,
      cols: 0,
      cells: JSON.stringify({}),
    })
    fetch("/api/sheet-cleaner").then(() => setSheets(prev => [...prev]))
  }

  return (
    <div className="p-6">
      <h2 className="text-xl font-bold mb-6">Limpar Planilhas</h2>

      {/* Cadastrar Planilha */}
      <Card className="mb-6">
        <h3 className="font-semibold mb-4">Nova Planilha</h3>
        <Form onSubmit={createSheet} className="space-y-4">
          <div>
            <label className="block text-sm font-medium">Nome</label>
            <Input
              value={newSheet.name}
              onChange={(e) => setNewSheet({ ...newSheet, name: e.target.value })}
              required
            />
          </div>
          <div>
            <label className="block text-sm font-medium">Linhas</label>
            <Input
              type="number"
              value={newSheet.rows}
              onChange={(e) => setNewSheet({ ...newSheet, rows: parseInt(e.target.value) })}
              min={1}
              required
            />
          </div>
          <div>
            <label className="block text-sm font-medium">Colunas</label>
            <Input
              type="number"
              value={newSheet.cols}
              onChange={(e) => setNewSheet({ ...newSheet, cols: parseInt(e.target.value) })}
              min={1}
              required
            />
          </div>
          <button type="submit" className="btn-primary">Criar Planilha</button>
        </Form>
      </Card>

      {/* Lista de Planilhas */}
      <Card>
        <h3 className="font-semibold mb-4">Planilhas Carregadas</h3>
        {sheets.length === 0 ? (
          <p className="text-muted-foreground">Nenhuma planilha cadastrada</p>
        ) : (
          <Table>
            <TableBody>
              {sheets.map((sheet) => (
                <TableRow key={sheet.id}>
                  <TableCell>{sheet.name}</TableCell>
                  <TableCell>{sheet.rows} x {sheet.cols}</TableCell>
                  <TableCell>
                    <button
                      className="text-sm text-red-600 hover:underline"
                      onClick={() => {
                        // TODO: remover planilha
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

export default SheetCleaner