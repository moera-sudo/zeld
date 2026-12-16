import { useCallback, useEffect, useMemo, useState } from 'react'

type Currency = { code: string; name: string; symbol: string }
type Quote = { rate: string; source: string; updatedAt: Date }
const currencies: Currency[] = [
  { code: 'usd', name: 'Доллар США', symbol: '$' }, { code: 'eur', name: 'Евро', symbol: '€' },
  { code: 'gbp', name: 'Фунт стерлингов', symbol: '£' }, { code: 'kzt', name: 'Казахстанский тенге', symbol: '₸' },
  { code: 'rub', name: 'Российский рубль', symbol: '₽' }, { code: 'jpy', name: 'Японская иена', symbol: '¥' },
  { code: 'cad', name: 'Канадский доллар', symbol: 'CA$' }, { code: 'aud', name: 'Австралийский доллар', symbol: 'A$' },
  { code: 'chf', name: 'Швейцарский франк', symbol: 'CHF' },
]

const SCALE = 10n ** 12n
function decimal(value: string) {
  const [whole = '0', fraction = ''] = value.split('.')
  return BigInt(whole || '0') * SCALE + BigInt((fraction + '0'.repeat(12)).slice(0, 12) || '0')
}
function exactConvert(amount: string, rate: string, inverse: boolean) {
  if (!amount || !/^\d*(\.\d*)?$/.test(amount) || !rate) return ''
  const a = decimal(amount), r = decimal(rate)
  if (!r) return ''
  const result = inverse ? a * SCALE / r : a * r / SCALE
  const text = result.toString().padStart(13, '0')
  const fraction = text.slice(-12).replace(/0+$/, '')
  return fraction ? `${text.slice(0, -12)}.${fraction}` : text.slice(0, -12)
}
function formatAmount(value: string, code: string) {
  if (!value || !/^\d*(\.\d*)?$/.test(value)) return '—'
  const [whole, fraction = ''] = value.split('.')
  const groups = (whole || '0').replace(/\B(?=(\d{3})+(?!\d))/g, '\u00a0')
  return `${groups}${fraction ? `,${fraction.slice(0, 8)}` : ''} ${code.toUpperCase()}`
}

async function primaryQuote(code: string, signal: AbortSignal): Promise<Quote> {
  const response = await fetch(`https://api.coingecko.com/api/v3/simple/price?ids=zcash&vs_currencies=${code}`, { signal })
  if (!response.ok) throw new Error('CoinGecko недоступен')
  const data = await response.json() as { zcash?: Record<string, number> }
  const rate = data.zcash?.[code]
  if (typeof rate !== 'number' || !Number.isFinite(rate) || rate <= 0) throw new Error('Курс не получен')
  return { rate: String(rate), source: 'CoinGecko', updatedAt: new Date() }
}
async function reserveQuote(code: string, signal: AbortSignal): Promise<Quote> {
  const response = await fetch('https://api.coinpaprika.com/v1/tickers/zec-zcash?quotes=USD', { signal })
  if (!response.ok) throw new Error('CoinPaprika недоступен')
  const data = await response.json() as { quotes?: { USD?: { price?: number } } }
  const usd = data.quotes?.USD?.price
  if (typeof usd !== 'number' || usd <= 0) throw new Error('Резервный курс не получен')
  if (code === 'usd') return { rate: String(usd), source: 'CoinPaprika · резерв', updatedAt: new Date() }
  const fx = await fetch(`https://api.frankfurter.app/latest?from=USD&to=${code.toUpperCase()}`, { signal })
  if (!fx.ok) throw new Error('Резервный курс валюты недоступен')
  const fxData = await fx.json() as { rates?: Record<string, number> }
  const fiat = fxData.rates?.[code.toUpperCase()]
  if (typeof fiat !== 'number') throw new Error('Валюта недоступна в резервном источнике')
  return { rate: exactConvert(String(usd), String(fiat), false), source: 'CoinPaprika + Frankfurter · резерв', updatedAt: new Date() }
}

export default function RatesPage() {
  const [code, setCode] = useState('usd')
  const [inverse, setInverse] = useState(false)
  const [amount, setAmount] = useState('1')
  const [quote, setQuote] = useState<Quote | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [checked, setChecked] = useState<Date | null>(null)
  const currency = currencies.find((item) => item.code === code) ?? currencies[0]
  const refresh = useCallback(async (signal: AbortSignal) => {
    setLoading(true); setError('')
    try { setQuote(await primaryQuote(code, signal)) }
    catch {
      if (signal.aborted) return
      try { setQuote(await reserveQuote(code, signal)); setError('Основной источник недоступен. Используется резервный курс.') }
      catch { if (!signal.aborted) setError('Не удалось получить курс. Проверьте интернет и попробуйте обновить страницу.') }
    } finally { if (!signal.aborted) { setChecked(new Date()); setLoading(false) } }
  }, [code])
  useEffect(() => {
    const controller = new AbortController()
    void refresh(controller.signal)
    const timer = window.setInterval(() => void refresh(controller.signal), 30_000)
    return () => { controller.abort(); window.clearInterval(timer) }
  }, [refresh])
  const result = useMemo(() => quote ? exactConvert(amount, quote.rate, inverse) : '', [amount, inverse, quote])
  const swap = () => { setInverse(!inverse); setAmount(result || '1') }
  const quickValues = inverse ? ['100', '1 000', '5 000', '10 000'] : ['0,1', '1', '5', '10']
  return <main className="page-shell">
    <header className="topbar"><a className="brand" href="#top"><span className="brand-mark">z</span><span>zeld</span></a><span className="topbar-label">ФИНАНСЫ <b>/</b> КУРСЫ</span><span className="network-pill"><i /> ZCASH NETWORK</span></header>
    <section className="hero" id="top"><div><div className="eyebrow"><span /> РЫНОЧНЫЕ ДАННЫЕ</div><h1>Курс <em>Zcash</em></h1><p>Актуальная цена ZEC и быстрый пересчёт в выбранную валюту.</p></div><div className="hero-coin" aria-hidden="true"><span>ⓩ</span><i /><b /></div></section>
    <section className="rate-card">
      <div className="card-topline"><div><div className="section-label">ТЕКУЩИЙ КУРС</div><div className="market-name"><span className="zec-mini">ⓩ</span> ZEC <span className="muted">/</span> {code.toUpperCase()}</div></div><div className="live-status"><i className={loading ? 'pulse' : ''} /> {loading && !quote ? 'ЗАГРУЗКА' : 'АВТООБНОВЛЕНИЕ'}</div></div>
      <div className="rate-row"><div className="rate-value">{quote ? formatAmount(quote.rate, code) : <span className="loading-copy">Получаем курс…</span>}</div><button className="refresh-button" onClick={() => void refresh(new AbortController().signal)} disabled={loading} aria-label="Обновить курс"><span className={loading ? 'spin' : ''}>↻</span></button></div>
      <div className="rate-meta"><span>1 ZEC = {quote ? formatAmount(quote.rate, code) : '—'}</span><b>·</b><span>Источник: {quote?.source ?? '—'}</span></div><div className="card-divider" />
      <div className="converter-heading"><div><div className="section-label">КОНВЕРТЕР</div><h2>Посчитайте сумму</h2></div><span className="exact-tag">◈ &nbsp;ТОЧНЫЙ РАСЧЁТ</span></div>
      <div className="converter-grid"><label className="amount-box"><span className="field-caption">ОТДАЁТЕ</span><div className="amount-control"><input inputMode="decimal" value={amount} onChange={(event) => setAmount(event.target.value.replace(',', '.'))} aria-label="Сумма для пересчёта" /><span className="currency-chip">{inverse ? code.toUpperCase() : 'ZEC'}</span></div></label><button className="swap-button" onClick={swap} aria-label="Поменять валюты местами">⇄</button><div className="amount-box result-box"><span className="field-caption">ПОЛУЧАЕТЕ</span><div className="amount-control result-control"><output>{result ? formatAmount(result, inverse ? 'zec' : code) : '—'}</output></div></div></div>
      <div className="presets"><span>БЫСТРЫЙ ВЫБОР</span>{quickValues.map((value) => { const normalized = value.replace(/[\s,]/g, (char) => char === ',' ? '.' : ''); return <button key={value} className={amount === normalized ? 'preset active' : 'preset'} onClick={() => setAmount(normalized)}>{value}</button> })}</div>
      <div className="card-divider lower-divider" /><div className="currency-row"><div><div className="section-label">ВАЛЮТА</div><div className="currency-description">Выберите, в чём показать стоимость ZEC</div></div><label className="select-wrap"><span className="currency-symbol">{currency.symbol}</span><select value={code} onChange={(event) => setCode(event.target.value)} aria-label="Валюта курса">{currencies.map((item) => <option key={item.code} value={item.code}>{item.code.toUpperCase()} — {item.name}</option>)}</select><span className="select-chevron">⌄</span></label></div>
    </section>
    <section className="trust-row"><div className="trust-item"><span className="trust-icon">↻</span><div><strong>Обновление каждые 30 секунд</strong><span>Свежие данные загружаются автоматически</span></div></div><div className="trust-item"><span className="trust-icon shield">◇</span><div><strong>{quote?.source ?? 'Два источника данных'}</strong><span>{quote ? `Проверено: ${checked?.toLocaleTimeString('ru-RU') ?? '—'}` : 'Резервный источник включится при сбое'}</span></div></div><div className="trust-item"><span className="trust-icon">◷</span><div><strong>{quote ? `Обновлено в ${quote.updatedAt.toLocaleTimeString('ru-RU')}` : 'Ждём данные'}</strong><span>Рыночная цена может меняться</span></div></div></section>
    {error && <div className="notice" role="status"><span>ⓘ</span>{error}</div>}
    <footer className="page-footer"><span>Курс носит информационный характер и может отличаться на биржах.</span><span>ДАННЫЕ РЫНКА <i /> ZELD</span></footer>
  </main>
}
