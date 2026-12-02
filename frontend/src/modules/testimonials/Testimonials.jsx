import React, { useState, useEffect } from "react"
import { useParams, useNavigate } from "react-router-dom"
import { Button, Input, Card, Table, TableBody, TableRow, TableCell, Form } from "@/components/ui"

import "./Testimonials.css"

const Testimonials = () => {
  const navigate = useNavigate()
  [testimonials, setTestimonials] = useState([])
  [newTestimonial, setNewTestimonial] = useState({
    name: "",
    role: "",
    text: "",
    rating: 5,
  })

  useEffect(() => {
    fetch("/api/testimonials")
      .then((res) => res.json())
      .then(setTestimonials)
      .catch(console.error)
  }, [])

  const createTestimonial = async (e) => {
    e.preventDefault()
    await fetch("/api/testimonials", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(newTestimonial),
    })
    setNewTestimonial({
      name: "",
      role: "",
      text: "",
      rating: 5,
    })
    fetch("/api/testimonials").then(() => setTestimonials(prev => [...prev]))
  }

  return (
    <div className="p-6">
      <h2 className="text-xl font-bold mb-6">Depoimentos</h2>

      {/* Cadastrar Depoimento */}
      <Card className="mb-6">
        <h3 className="font-semibold mb-4">Novo Depoimento</h3>
        <Form onSubmit={createTestimonial} className="space-y-4">
          <div>
            <label className="block text-sm font-medium">Nome</label>
            <Input
              value={newTestimonial.name}
              onChange={(e) => setNewTestimonial({ ...newTestimonial, name: e.target.value })}
              required
            />
          </div>
          <div>
            <label className="block text-sm font-medium">Função</label>
            <Input
              value={newTestimonial.role}
              onChange={(e) => setNewTestimonial({ ...newTestimonial, role: e.target.value })}
            />
          </div>
          <div>
            <label className="block text-sm font-medium">Texto</label>
            <Input
              value={newTestimonial.text}
              onChange={(e) => setNewTestimonial({ ...newTestimonial, text: e.target.value })}
              required
            />
          </div>
          <div>
            <label className="block text-sm font-medium">Avaliação</label>
            <Select
              value={newTestimonial.rating}
              onChange={(e) => setNewTestimonial({ ...newTestimonial, rating: Number(e.target.value) })}
            >
              <option value="1">1 estrela</option>
              <option value="2">2 estrelas</option>
              <option value="3">3 estrelas</option>
              <option value="4">4 estrelas</option>
              <option value="5">5 estrelas</option>
            </Select>
          </div>
          <button type="submit" className="btn-primary">Criar Depoimento</button>
        </Form>
      </Card>

      {/* Lista de Depoimentos */}
      <Card>
        <h3 className="font-semibold mb-4">Depositos Cadastrados</h3>
        {testimonials.length === 0 ? (
          <p className="text-muted-foreground">Nenhum depoimento cadastrado</p>
        ) : (
          <Table>
            <TableBody>
              {testimonials.map((testimonial) => (
                <TableRow key={testimonial.id}>
                  <TableCell>{testimonial.name}</TableCell>
                  <TableCell>{testimonial.role}</TableCell>
                  <TableCell>{testimonial.text}</TableCell>
                  <TableCell>
                    <span
                      className={`px-2 py-1 rounded text-xs ${ratingClass(testimonial.rating)}`}
                    >
                      {testimonial.rating}★
                    </span>
                  </TableCell>
                  <TableCell>
                    <button
                      className="text-sm text-red-600 hover:underline"
                      onClick={() => {
                        // TODO: remover depoimento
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

function ratingClass(rating) {
  const classes = [
    "bg-red-100 text-red-800",
    "bg-orange-100 text-orange-800",
    "bg-yellow-100 text-yellow-800",
    "bg-light-green-100 text-light-green-800",
    "bg-green-100 text-green-800",
  ]
  return classes[rating - 1] || classes[0]
}

export default Testimonials