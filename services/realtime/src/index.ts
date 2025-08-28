
import { createServer } from 'http'
import { Server } from 'socket.io'
import * as url from 'url'
const client = require('prom-client')

const port = process.env.REALTIME_PORT ? parseInt(process.env.REALTIME_PORT) : 8082
const httpServer = createServer(async (req, res) => {
  const parsed = url.parse(req.url || '')
  if (parsed.pathname === '/metrics') {
    res.setHeader('Content-Type', client.register.contentType)
    res.end(await client.register.metrics())
    return
  }
})
const io = new Server(httpServer, { cors: { origin: '*' } })

const counter = new client.Counter({ name: 'ws_connections_total', help: 'Total WS connections' })
io.on('connection', (socket) => {
  counter.inc()
  socket.emit('hello', { msg: 'Welcome to Realtime Service' })
  socket.on('ping', () => socket.emit('pong'))
})
httpServer.listen(port, () => {
  console.log(`Realtime service listening on ${port}`)
})
