import type { Board, Ticker } from '../lib/market'

export function ticker(overrides: Partial<Ticker> = {}): Ticker {
  return {
    slug: 'x', ticker: 'XXXX', query: 'X', kind: 'slang', group: 'extra', live: false,
    price: 10, change: { '1d': [0, 0], '7d': [0, 0], '30d': [0, 0] },
    high_90d: 12, high_date: '2026-11-01', low_90d: 2, off_high_pct: -16.7, status: 'Steady',
    spark: [1, 2, 3], daily: [1, 2, 3], candles: [], forecast: null, league: null, drifted: false,
    ...overrides,
  }
}

const dates = Array.from({ length: 28 }, (_, i) => new Date(Date.UTC(2026, 9, 31 + i)).toISOString().slice(0, 10))

export function board(): Board {
  const candles: Ticker['candles'] = [['2026-11-02', 10, 14, 9, 13], ['2026-11-09', 13, 13, 6, 7], ['2026-11-16', 7, 12, 7, 11]]
  const forecast = { dates: ['2026-11-28', '2026-11-29'], q10: [6, 5], q50: [10, 9], q90: [15, 16], target: 9, low: 5, high: 16 }
  return {
    as_of: '2026-11-27', start: '2026-08-29', built_utc: '2026-11-29T00:00:00+00:00', anchor: 'Marites',
    dates, composite: dates.map((d, i) => [d, 100 + i]),
    counts: { Rallying: 1, Steady: 1, Sliding: 0, Halted: 1 },
    tickers: [
      ticker({ slug: 'marites', ticker: 'MRTS', query: 'Marites', price: 40, candles, forecast, change: { '1d': [1, 2.5], '7d': [-2, -5], '30d': [4, 11] },
        league: { peak: 29, peak_month: '2021-09', attention_share_pct: 12.5, last_12m: 9 } }),
      ticker({ slug: 'esmiringhoy', ticker: 'ESMR', query: 'Esmiringhoy', live: true, price: 6, status: 'Rallying', candles, change: { '1d': [1, 20], '7d': [5, 500], '30d': [6, null] } }),
      ticker({ slug: 'pak_ganern', ticker: 'PAKG', query: 'Pak Ganern', price: 0.1, status: 'Halted', drifted: true, candles, change: { '1d': [0, null], '7d': [0, null], '30d': [0.05, null] } }),
    ],
    discoveries: [{ term: 'peemak', growth_pct: 1750, seen_in: ['“peemak tagalog” (90 days)'] }],
  }
}
