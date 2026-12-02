import React, { useState, useEffect } from "react"
import { useParams, useNavigate } from "react-router-dom"
import { Button, Input, Select, Option, Card, Table, TableBody, TableRow, TableCell, Form } from "@/components/ui"

import "./Bookings.css"

const Bookings = () => {
  const navigate = useNavigate()
  const [services, setServices] = useState([])
  const [bookings, setBookings] = useState([])
  const [newService, setNewService] = useState({
    name: "",
    duration: 60,
    price: 0,
    day: "",
  })
  const [newBooking, setNewBooking] = useState({
    service_id: "",
    client_name: "",
    client_whatsapp: "",
    date: "",
  })

  useEffect(() => {
    fetch("/api/bookings/services")
      .then((res) => res.json())
      .then(setServices)
      .catch(console.error)
    fetch("/api/bookings/today")
      .then((res) => res.json())
      .then(setBookings)
      .catch(console.error)
  }, [])

  const createService = async (e) => {
    e.preventDefault()
    await fetch("/api/bookings/services", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(newService),
    })
    setNewService({ name: "", duration: 60, price: 0, day: "" })
    fetch("/api/bookings/services").then(() => setServices(prev => [...prev]))
  }

  const createBooking = async (e) => {
    e.preventDefault()
    await fetch("/api/bookings/bookings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(newBooking),
    })
    setNewBooking({
      service_id: "",
      client_name: "",
      client_whatsapp: "",
      date: "",
    })
    fetch("/api/bookings/today").then(() => setBookings(prev => [...prev]))
  }

  return (
    <div className="p-6">
      <h2 className="text-xl font-bold mb-6">Gerenciar Agendamentos</h2>

      {/* Cadastrar Serviço */}
      <Card className="mb-6">
        <h3 className="font-semibold mb-4">Cadastrar Serviço</h3>
        <Form onSubmit={createService} className="space-y-4">
          <div>
            <label className="block text-sm font-medium">Nome do Serviço</label>
            <Input
              value={newService.name}
              onChange={(e) => setNewService({ ...newService, name: e.target.value })}
              required
            />
          </div>
          <div>
            <label className="block text-sm font-medium">Duração (min)</label>
            <Input
              type="number"
              value={newService.duration}
              onChange={(e) => setNewService({ ...newService, duration: parseInt(e.target.value) })}
              min={1}
            />
          </div>
          <div>
            <label className="block text-sm font-medium">Preço (R$)</label>
            <Input
              type="number"
              value={newService.price}
              onChange={(e) => setNewService({ ...newService, price: parseFloat(e.target.value) })}
              min={0}
              step={10}
            />
          </div>
          <div>
            <label className="block text-sm font-medium">Dia da Semana</label>
            <Select
              value={newService.day}
              onChange={(e) => setNewService({ ...newService, day: e.target.value })}
            >
              <option value="">Selecione o dia</option>
              <option value="monday">Segunda-feira</option>
              <option value="tuesday">Terça-feira</option>
              <option value="wednesday">Quarta-feira</option>
              <option value="thursday">Quinta-feira</option>
              <option value="friday">Sexta-feira</option>
              <option value="saturday">Sábado</option>
              <option value="sunday">Domingo</option>
            </Select>
          </div>
          <button type="submit" className="btn-primary">Criar Serviço</button>
        </Form>
      </Card>

      {/* Lista de Serviços */}
      <Card>
        <h3 className="font-semibold mb-4">Meus Serviços</h3>
        {services.length === 0 ? (
          <p className="text-muted-foreground">Nenhum serviço cadastrado</p>
        ) : (
          <Table>
            <TableBody>
              {services.map((service) => (
                <TableRow key={service.id}>
                  <TableCell>{service.name}</TableCell>
                  <TableCell>{service.duration_minutes} min</TableCell>
                  <TableCell>R$ {service.price.toFixed(2)}</TableCell>
                  <TableCell>{service.day_of_week || "Todos os dias"</TableCell>
                  <TableCell>
                    <button
                      className="text-sm text-red-600 hover:underline"
                      onClick={() => {
                        // TODO: deletar serviço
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

      {/* Hoje's Agendamentos */}
      <Card className="mt-6">
        <h3 className="font-semibold mb-4">Agendamentos de Hoje</h3>
        {bookings.length === 0 ? (
          <p className="text-muted-foreground">Nenhum agendamento para hoje</p>
        ) : (
          <Table>
            <TableBody>
              {bookings.map((booking) => (
                <TableRow key={booking.id}>
                  <TableCell>
                    <div>
                      <strong>{booking.client_name}</strong>
                      <br />
                      <small>{booking.client_whatsapp}</small>
                    </div>
                  </TableCell>
                  <TableCell>{booking.date}</TableCell>
                  <TableCell>
                    <span
                      className={`px-2 py-1 rounded text-xs ${
                        booking.status === "pending" ? "bg-yellow-100 text-yellow-800" :
                        booking.status === "confirmed" ? "bg-green-100 text-green-800" :
                        "bg-gray-100 text-gray-800"
                      }`}
                    >
                      {booking.status}
                    </span>
                  </TableCell>
                  <TableCell>
                    <button
                      className="text-sm text-blue-600 hover:underline"
                      onClick={() => {
                        // TODO: abrir confirmação
                        navigate(`/b/confirm/${booking.confirmation_token}`)
                      }}
                    >
                      Confirmar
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

export default Bookings