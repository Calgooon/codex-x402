// A door that keeps its paid answers, for tools/smoke.py: the reference's auth and payment
// middleware, as in upstream/scripts/reference-check/door.mjs, with a manifest that names
// `/payments/{txid}` and that route, free, giving the kept answer. The wallet is a stub.
import express from 'express'
import { ProtoWallet, PrivateKey } from '@bsv/sdk'
import { createAuthMiddleware } from '@bsv/auth-express-middleware'
import { createPaymentMiddleware } from '@bsv/payment-express-middleware'

const wallet = new ProtoWallet(PrivateKey.fromRandom())
wallet.internalizeAction = async () => ({ accepted: true })
const kept = new Map()

const app = express()
app.get('/.well-known/x402-info', (req, res) => {
  res.json({ capabilities: { paymentStatus: '/payments/{txid}' } })
})
app.use(createAuthMiddleware({ wallet, captureRawBody: true }))
app.use(createPaymentMiddleware({
  wallet, calculateRequestPrice: req => req.path.startsWith('/payments/') ? 0 : 100
}))
app.post('/paid', (req, res) => {
  const body = { ok: true, echo: req.body }
  kept.set(req.payment.txid, body)
  res.json(body)
})
app.get('/payments/:txid', (req, res) => {
  const { txid } = req.params
  if (!kept.has(txid)) return res.status(404).json({ txid, state: 'not_known' })
  res.json({ txid, state: 'served', answer: { status: 200, body: kept.get(txid) } })
})
app.listen(Number(process.argv[2]), '127.0.0.1')
