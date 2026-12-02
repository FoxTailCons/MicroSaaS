import React, { useState, useEffect } from "react"
import { useParams, useNavigate } from "react-router-dom"
import { Button, Input, Card, Table, TableBody, TableRow, TableCell, Form } from "@/components/ui"

import "./StatusPage.css"

const StatusPage = () => {
  const navigate = useNavigate()
  [pages, setPages] = useState([])
  [newPage, setNewPage] = useState({
    name: "",
    slug: "",
    status: "online",
    content: "",
  })

  useEffect(() => {
    fetch("/api/status-page")
      .then((res) => res.json())
      .then(setPages)
      .catch(console.error)
  }, [])

  const createPage = async (e) => {
    e.preventDefault()
    await fetch("/api/status-page", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(newPage),
    })
    setNewPage({
      name: "",
      slug: "",
      status: "online",
      content: "",
    })
    fetch("/api/status-page").then(() => setPages(prev => [...prev]))
  }

  return (
    <div className="p-6">
      <h2 className="text-xl font-bold mb-6">Status Page</h2>

      {/* Cadastrar Página */}
      <Card className="mb-6">
        <h3 className="font-semibold mb-4">Nova Página</h3>
        <Form onSubmit={createPage} className="space-y-4">
          <div>
            <label className="block text-sm font-medium">Nome</label>
            <Input
              value={newPage.name}
              onChange={(e) => setNewPage({ ...newPage, name: e.target.value })}
              required
            />
          </div>
          <div>
            <label className="block text-sm font-medium">Slug</label>
            <Input
              value={newPage.slug}
              onChange={(e) => setNewPage({ ...newPage, slug: e.target.value })}
              required
            />
          </div>
          <div>
            <label className="block text-sm font-medium">Status</label>
            <Select
              value={newPage.status}
              onChange={(e) => setNewPage({ ...newPage, status: e.target.value })}
            >
              <option value="">Selecione o status</option>
              <option value="online">Online</option>
              <option value="offline">Offline</option>
              <option value="maintenance">Manutenção</option>
            </Select>
          </div>
          <div>
            <label className="block text-sm font-medium">Conteúdo</label>
            <Input
              value={newPage.content}
              onChange={(e) => setNewPage({ ...newPage, content: e.target.value })}
              required
            />
          </div>
          <button type="submit" className="btn-primary">Criar Página</button>
        </Form>
      </Card>

      {/* Lista de Páginas */}
      <Card>
        <h3 className="font-semibold mb-4">Páginas de Status</h3>
        {pages.length === 0 ? (
          <p className="text-muted-foreground">Nenhuma página cadastrada</p>
        ) : (
          <Table>
            <TableBody>
              {pages.map((page) => (
                <TableRow key={page.id}>
                  <TableCell>{page.name}</TableCell>
                  <TableCell>{page.slug}</TableCell>
                  <TableCell>
                    <span
                      className={`px-2 py-1 rounded text-xs ${page.status === "online" ? "bg-green-100 text-green-800" : page.status === "offline" ? "bg-red-100 text-red-800" : "bg-yellow-100 text-yellow-800"}`}
                    >
                      {page.status}
                    </span>
                  </TableCell>
                  <TableCell>
                    <button
                      className="text-sm text-red-600 hover:underline"
                      onClick={() => {
                        // TODO: remover página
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

export default StatusPage