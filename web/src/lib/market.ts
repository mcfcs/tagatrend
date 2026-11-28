import useSWR from 'swr'
import { fetchJson } from './api'
import { formatNumber } from './format'

export type Status = 'Rallying' | 'Steady' | 'Sliding' | 'Halted'
/** [points, percent]; percent is null when the base is too small for a percentage to mean anything. */
export type Change = [number | null, number | null]
/** [week start (Monday), open, high, low, close] from daily values. */
export type Candle = [string, number, number, number, number]

export interface TickerForecast {
  dates: string[]
  q10: number[]
  q50: number[]
  q90: number[]
  target: number
  low: number
  high: number
}

export interface Ticker {
  slug: string
  ticker: string
  query: string
  kind: 'slang' | 'meme' | 'fad' | 'news' | null
  group: 'core' | 'extra' | 'search'
  live: boolean
  price: number
  change: Record<'1d' | '7d' | '30d', Change>
  high_90d: number
  high_date: string
  low_90d: number
  off_high_pct: number | null
  status: Status
  spark: number[]
  daily: number[]
  candles: Candle[]
  forecast: TickerForecast | null
  league: { peak: number; peak_month: string; attention_share_pct: number; last_12m: number } | null
  drifted: boolean
}

export interface Discovery {
  term: string
  growth_pct: number
  seen_in: string[]
}

export interface Board {
  as_of: string
  start: string
  built_utc: string
  anchor: string | null
  dates: string[]
  composite: [string, number][]
  counts: Record<Status, number>
  tickers: Ticker[]
  discoveries: Discovery[]
}

export interface MarketResponse {
  board: Board | null
  refreshing: boolean
  error: string | null
  age_hours: number | null
}

/** Polls every 10 s while the server is refreshing the board, otherwise loads once. */
export function useMarket() {
  return useSWR<MarketResponse>('/api/market', (url: string) => fetchJson<MarketResponse>(url), {
    revalidateOnFocus: false,
    keepPreviousData: true,
    refreshInterval: (latest) => (latest?.refreshing ? 10_000 : 0),
  })
}

export type Sort = 'price' | 'move' | 'name'
export type Show = 'all' | 'trading' | 'halted'

export function direction(change: Change): 'up' | 'down' | 'flat' {
  const [pts, pct] = change
  const value = pct ?? pts
  if (value === null || Math.abs(value) < 0.5) return 'flat'
  return value > 0 ? 'up' : 'down'
}

/** Prices span 0.01 to 100; small ones need two decimals to show any movement. */
export function formatPrice(value: number | null | undefined) {
  if (value === null || value === undefined) return '—'
  return formatNumber(value, value < 10 ? 2 : 1)
}

/** "+12%" when a percentage means something, otherwise the move in points ("+0.40 pts"). */
export function formatChange(change: Change) {
  const [pts, pct] = change
  if (pct !== null) {
    const rounded = Math.round(pct)
    if (rounded === 0) return '0%'
    return `${rounded > 0 ? '+' : '−'}${Math.abs(rounded).toLocaleString('en-PH')}%`
  }
  if (pts === null) return '—'
  if (Math.abs(pts) < 0.005) return '0 pts'
  return `${pts > 0 ? '+' : '−'}${formatNumber(Math.abs(pts), 2)} pts`
}

/** The comparable 7-day move: percent where defined, else points scaled so a full point ~ +100%. */
function moveScore(t: Ticker) {
  const [pts, pct] = t.change['7d']
  return pct ?? (pts ?? 0) * 100
}

export function arrange(rows: Ticker[], sort: Sort, show: Show) {
  const kept = rows.filter((t) => (show === 'all' ? true : show === 'halted' ? t.status === 'Halted' : t.status !== 'Halted'))
  return kept.toSorted((a, b) => {
    if (sort === 'name') return a.ticker.localeCompare(b.ticker)
    if (sort === 'move') return moveScore(b) - moveScore(a)
    return b.price - a.price
  })
}

/** Biggest 7-day risers and fallers among trading tickers. */
export function movers(rows: Ticker[], n = 5) {
  const trading = rows.filter((t) => t.status !== 'Halted' && t.change['7d'][0] !== null)
  const ranked = trading.toSorted((a, b) => moveScore(b) - moveScore(a))
  return {
    gainers: ranked.filter((t) => direction(t.change['7d']) === 'up').slice(0, n),
    losers: ranked.toReversed().filter((t) => direction(t.change['7d']) === 'down').slice(0, n),
  }
}

/** The forecast target against today's price, as a percent; null without a usable base. */
export function upside(t: Ticker) {
  if (!t.forecast || t.price < 0.5) return null
  return 100 * (t.forecast.target / t.price - 1)
}
