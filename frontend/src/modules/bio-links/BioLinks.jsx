import React, { useState, useEffect } from "react"
import { useParams, useNavigate } from "react-router-dom"
import { Button, Input, Card, Table, TableBody, TableRow, TableCell, Form } from "@/components/ui"

import "./BioLinks.css"

const BioLinks = () => {
  const navigate = useNavigate()
  [bioLinks, setBioLinks] = useState([])
  [newLink, setNewLink] = useState({
    nickname: "",
    target_url: "",
  })

  useEffect(() => {
    fetch("/api/bio-links")
      .then((res) => res.json())
      .then(setBioLinks)
      .catch(console.error)
  }, [])

  const createLink = async (e) => {
    e.preventDefault()
    await fetch("/api/bio-links", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(newLink),
    })
    setNewLink({
      nickname: "",
      target_url: "",
    })
    fetch("/api/bio-links").then(() => setBioLinks(prev => [...prev]))
  }

  return (
    <div className="p-6">
      <h2 className="text-xl font-bold mb-6">Links na Bio</h2>

      {/* Cadastrar Link */}
      <Card className="mb-6">
        <h3 className="font-semibold mb-4">Novo Link</h3>
        <Form onSubmit={createLink} className="space-y-4">
          <div>
            <label className="block text-sm font-medium">Apelido</label>
            <Input
              value={newLink.nickname}
              onChange={(e) => setNewLink({ ...newLink, nickname: e.target.value })}
              required
            />
          </div>
          <div>
            <label className="block text-sm font-medium">URL de Destino</label>
            <Input
              value={newLink.target_url}
              onChange={(e) => setNewLink({ ...newLink, target_url: e.target.value })}
              required
            />
          </div>
          <button type="submit" className="btn-primary">Adicionar Link</button>
        </Form>
      </Card>

      {/* Lista de Links */}
      <Card>
        <h3 className="font-semibold mb-4">Meus Links</h3>
        {bioLinks.length === 0 ? (
          <p className="text-muted-foreground">Nenhum link cadastrado</p>
        ) : (
          <Table>
            <TableBody>
              {bioLinks.map((link) => (
                <TableRow key={link.id}>
                  <TableCell>{link.nickname}</TableCell>
                  <TableCell>{link.target_url}</TableCell>
                  <TableCell>
                    <button
                      className="text-sm text-red-600 hover:underline"
                      onClick={() => {
                        // TODO: remover link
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

export default BioLinks