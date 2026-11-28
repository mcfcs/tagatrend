import { describe, expect, it } from 'vitest'
import { ticker } from '../test/fixtures'
import { arrange, direction, formatChange, formatPrice, movers, upside } from './market'

describe('formatChange', () => {
  it('shows a percent when there is one', () => {
    expect(formatChange([3, 42.4])).toBe('+42%')
    expect(formatChange([-3, -1250])).toBe('−1,250%')
    expect(formatChange([0.1, 0.3])).toBe('0%')
  })
  it('falls back to points from a tiny base', () => {
    expect(formatChange([0.4, null])).toBe('+0.40 pts')
    expect(formatChange([-0.4, null])).toBe('−0.40 pts')
    expect(formatChange([null, null])).toBe('—')
  })
})

describe('direction', () => {
  it('reads percent first, then points, with a dead band', () => {
    expect(direction([1, 30])).toBe('up')
    expect(direction([-1, -30])).toBe('down')
    expect(direction([0.2, 0.3])).toBe('flat')
    expect(direction([2, null])).toBe('up')
  })
})

describe('formatPrice', () => {
  it('uses two decimals under 10', () => {
    expect(formatPrice(3.456)).toBe('3.46')
    expect(formatPrice(42.04)).toBe('42.0')
    expect(formatPrice(null)).toBe('—')
  })
})

describe('arrange and movers', () => {
  const rows = [
    ticker({ slug: 'a', ticker: 'BBB', price: 5, change: { '1d': [0, 0], '7d': [2, 80], '30d': [0, 0] }, status: 'Rallying' }),
    ticker({ slug: 'b', ticker: 'AAA', price: 50, change: { '1d': [0, 0], '7d': [-10, -40], '30d': [0, 0] }, status: 'Sliding' }),
    ticker({ slug: 'c', ticker: 'CCC', price: 0.1, change: { '1d': [0, null], '7d': [0, null], '30d': [0, null] }, status: 'Halted' }),
    ticker({ slug: 'd', ticker: 'DDD', price: 1, change: { '1d': [0, null], '7d': [1.5, null], '30d': [0, null] }, status: 'Rallying' }),
  ]
  it('sorts by price, move or name, and filters halted tickers', () => {
    expect(arrange(rows, 'price', 'all').map((t) => t.slug)).toEqual(['b', 'a', 'd', 'c'])
    expect(arrange(rows, 'move', 'trading').map((t) => t.slug)).toEqual(['d', 'a', 'b'])
    expect(arrange(rows, 'name', 'halted').map((t) => t.slug)).toEqual(['c'])
  })
  it('splits gainers from losers and skips halted ones', () => {
    const { gainers, losers } = movers(rows)
    expect(gainers.map((t) => t.slug)).toEqual(['d', 'a'])
    expect(losers.map((t) => t.slug)).toEqual(['b'])
  })
})

describe('upside', () => {
  it('compares the target with the price', () => {
    const f = { dates: [], q10: [], q50: [], q90: [], target: 15, low: 10, high: 20 }
    expect(upside(ticker({ price: 10, forecast: f }))).toBeCloseTo(50)
    expect(upside(ticker({ price: 0.2, forecast: f }))).toBeNull()
    expect(upside(ticker({ forecast: null }))).toBeNull()
  })
})
