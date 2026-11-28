import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { SWRConfig } from 'swr'
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest'
import { board } from '../test/fixtures'
import { Market } from './Market'

beforeAll(() => {
  // jsdom has no layout: give charts a width and make scrolling a no-op.
  globalThis.ResizeObserver = class { observe() {} disconnect() {} unobserve() {} } as unknown as typeof ResizeObserver
  Element.prototype.scrollIntoView = () => {}
})
afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

function renderMarket(response: object, status = 200, url = '/market') {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify(response), { status }))
  return render(
    <SWRConfig value={{ provider: () => new Map(), dedupingInterval: 0 }}>
      <MemoryRouter initialEntries={[url]}><Market /></MemoryRouter>
    </SWRConfig>,
  )
}

const ok = () => ({ board: board(), refreshing: false, error: null, age_hours: 2 })

describe('Market page', () => {
  it('lists every ticker, highest price first', async () => {
    renderMarket(ok())
    const table = await screen.findByRole('table')
    const rows = within(table).getAllByRole('row').slice(1)
    expect(rows.map((r) => within(r).getAllByText(/^[A-Z]{4}$/)[0].textContent)).toEqual(['MRTS', 'ESMR', 'PAKG'])
    expect(screen.getByText('Data to Nov 27, 2026')).toBeTruthy()
  })

  it('filters to halted tickers and sorts by the 7-day move', async () => {
    renderMarket(ok())
    await screen.findByRole('table')
    fireEvent.click(screen.getByRole('radio', { name: 'Halted' }))
    expect(within(screen.getByRole('table')).getAllByRole('row')).toHaveLength(2)
    fireEvent.click(screen.getByRole('radio', { name: 'All' }))
    fireEvent.click(screen.getByRole('radio', { name: '7-day move' }))
    const first = within(screen.getByRole('table')).getAllByRole('row')[1]
    expect(within(first).getAllByText('ESMR')).toHaveLength(1)
  })

  it('opens a ticker and explains a halted one', async () => {
    renderMarket(ok())
    const table = await screen.findByRole('table')
    fireEvent.click(within(table).getByText('PAKG'))
    expect(await screen.findByText(/Trading halted/)).toBeTruthy()
    expect(screen.getByText(/was about something else/)).toBeTruthy()
  })

  it('shows tiny moves in points, not percent', async () => {
    renderMarket(ok(), 200, '/market?t=pak_ganern')
    await screen.findByRole('table')
    expect(screen.getAllByText('+0.05 pts').length).toBeGreaterThan(0)
  })

  it('says how to build the board when there is none', async () => {
    renderMarket({ error: 'No market board yet.' }, 404)
    expect(await screen.findByText(/Run scripts\/refresh_market.py/)).toBeTruthy()
  })
})
