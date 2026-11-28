import { Link, useNavigate, useSearchParams } from 'react-router'
import { CandleChart, CandleLegend } from '../components/charts/CandleChart'
import { Sparkline } from '../components/charts/Sparkline'
import { TimeChart, toData } from '../components/charts/TimeChart'
import { TitleRow } from '../components/Shell'
import { Bar, Card, ErrorNote, KpiStrip, Segmented } from '../components/ui'
import { ApiError } from '../lib/api'
import { formatDay, formatMonth, formatNumber, plural } from '../lib/format'
import {
  arrange, direction, formatChange, formatPrice, movers, upside, useMarket,
  type Board, type Change, type Show, type Sort, type Status, type Ticker,
} from '../lib/market'

const STATUS_STYLE: Record<Status, string> = {
  Rallying: 'bg-pill-positive-bg text-pill-positive-ink',
  Sliding: 'bg-pill-negative-bg text-pill-negative-ink',
  Steady: 'bg-pill-neutral-bg text-pill-neutral-ink',
  Halted: 'bg-transparent text-muted ring-1 ring-inset ring-control',
}
const STATUS_HELP: Record<Status, string> = {
  Rallying: 'Up 25% or more over 7 days',
  Sliding: 'Down 25% or more over 7 days',
  Steady: 'Moved less than 25% over 7 days',
  Halted: 'Below Google’s reporting threshold for the last 90 days',
}
const KIND_LABEL = { slang: 'Slang', meme: 'Meme', fad: 'Fad', news: 'News' } as const

export function StatusPill({ status }: { status: Status }) {
  return (
    <span title={STATUS_HELP[status]} className={`inline-flex h-5 flex-none items-center whitespace-nowrap rounded-full px-2 text-small font-medium ${STATUS_STYLE[status]}`}>
      {status}
    </span>
  )
}

/** A change with its direction as a glyph and a sign, so it never rests on colour alone. */
export function Move({ change, className = '' }: { change: Change; className?: string }) {
  const dir = direction(change)
  const tone = dir === 'up' ? 'text-positive' : dir === 'down' ? 'text-negative' : 'text-muted'
  const glyph = dir === 'up' ? '▲' : dir === 'down' ? '▼' : ''
  return (
    <span className={`whitespace-nowrap num ${tone} ${className}`}>
      {glyph ? <span aria-hidden className="mr-1 text-[9px] align-[1px]">{glyph}</span> : null}
      {formatChange(change)}
    </span>
  )
}

function Composite({ board }: { board: Board }) {
  const points = toData(board.composite)
  const first = board.composite[0]?.[1]
  const last = board.composite[board.composite.length - 1]?.[1]
  return (
    <Card title="Tagatrend composite" aside={<span className="text-small text-muted">Equal-weight, 100 on {formatDay(board.composite[0]?.[0])}</span>}>
      <TimeChart
        label={`Composite of every trading ticker over 90 days, from ${formatNumber(first, 0)} to ${formatNumber(last, 0)}`}
        height={220}
        lines={[{ id: 'composite', label: 'Composite', points, color: '#0038a8' }]}
      />
      <p className="mt-3 text-small text-muted">
        The sum of every trading ticker&rsquo;s price, indexed to 100 on the first day. It moves when the whole market of Filipino slang searches moves, not one term.
      </p>
    </Card>
  )
}

function MoverList({ title, rows, select }: { title: string; rows: Ticker[]; select: (slug: string) => void }) {
  return (
    <div className="min-w-0">
      <h3 className="mb-1 text-small text-muted">{title}</h3>
      {rows.length ? (
        <ul>
          {rows.map((t) => (
            <li key={t.slug}>
              <button type="button" onClick={() => select(t.slug)} className="flex h-10 w-full items-center justify-between gap-3 rounded-control px-2 text-left hover:bg-raised">
                <span className="min-w-0">
                  <span className="font-mono text-small font-medium text-ink">{t.ticker}</span>
                  <span translate="no" className="ml-2 truncate text-small text-muted">{t.query}</span>
                </span>
                <Move change={t.change['7d']} className="text-body" />
              </button>
            </li>
          ))}
        </ul>
      ) : (
        <p className="px-2 py-2 text-small text-muted">None this week.</p>
      )}
    </div>
  )
}

function Movers({ board, select }: { board: Board; select: (slug: string) => void }) {
  const { gainers, losers } = movers(board.tickers)
  return (
    <Card title="Biggest 7-day moves">
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-1">
        <MoverList title="Gainers" rows={gainers} select={select} />
        <MoverList title="Losers" rows={losers} select={select} />
      </div>
    </Card>
  )
}

function Detail({ t, asOf }: { t: Ticker; asOf: string }) {
  const up = upside(t)
  return (
    <Card
      id="detail"
      title={
        <span className="flex flex-wrap items-baseline gap-x-3">
          <span className="font-mono">{t.ticker}</span>
          <Link to={`/trend/${t.slug}`} translate="no" className="text-body font-normal text-observed hover:underline">{t.query}</Link>
        </span>
      }
      aside={<CandleLegend forecast={!!t.forecast} />}
    >
      <div className="mb-4 flex flex-wrap items-end gap-x-8 gap-y-3">
        <div>
          <div className="text-small text-muted">Price, {formatDay(asOf)}</div>
          <div className="flex items-baseline gap-3">
            <span className="text-kpi text-ink">{formatPrice(t.price)}</span>
            <Move change={t.change['1d']} className="text-body" />
          </div>
        </div>
        <dl className="flex flex-wrap gap-x-8 gap-y-2 text-small">
          <div><dt className="text-muted">7 days</dt><dd><Move change={t.change['7d']} className="text-body" /></dd></div>
          <div><dt className="text-muted">30 days</dt><dd><Move change={t.change['30d']} className="text-body" /></dd></div>
          <div><dt className="text-muted">90-day high</dt><dd className="text-body text-ink num">{formatPrice(t.high_90d)} <span className="text-muted">on {formatDay(t.high_date)}</span></dd></div>
          {t.forecast ? (
            <div>
              <dt className="text-muted">4-week target</dt>
              <dd className="text-body text-ink num">
                {formatPrice(t.forecast.target)} <span className="text-muted">({formatPrice(t.forecast.low)} to {formatPrice(t.forecast.high)})</span>
                {up !== null ? <Move change={[t.forecast.target - t.price, up]} className="ml-2" /> : null}
              </dd>
            </div>
          ) : null}
          {t.league ? (
            <div><dt className="text-muted">All-time peak</dt><dd className="text-body text-ink num">{formatMonth(t.league.peak_month)}</dd></div>
          ) : null}
        </dl>
      </div>
      {t.status === 'Halted' ? (
        <p className="rounded-card border border-dashed border-control px-4 py-6 text-center text-body text-muted">
          Trading halted: {t.query} stayed below Google&rsquo;s reporting threshold for the last 90 days, so there is nothing to chart. <Link to={`/trend/${t.slug}`} className="text-observed hover:underline">See its full history</Link>.
        </p>
      ) : (
        <CandleChart candles={t.candles} forecast={t.forecast} label={`${t.ticker}, ${t.query}: weekly candles of daily search interest${t.forecast ? ', then a four-week forecast' : ''}`} />
      )}
      {t.drifted ? (
        <p className="mt-3 text-small text-ink">
          <span aria-hidden className="mr-1">⚑</span>
          Meaning check: a later wave of searches for &ldquo;{t.query}&rdquo; was about something else. <Link to={`/trend/${t.slug}#searched`} className="text-observed hover:underline">See what people searched</Link>.
        </p>
      ) : null}
      <p className="mt-3 text-small text-muted">
        One candle per week: open is Monday&rsquo;s interest, close is Sunday&rsquo;s, and the wick spans the week&rsquo;s high and low.
        {t.forecast ? ' The forecast is the trained ensemble (XGBoost, MLP and TimesFM) run on these 90 days; its range holds 80% of outcomes in backtests.' : ''}
      </p>
    </Card>
  )
}

export function BoardTable({ rows, selected, select }: { rows: Ticker[]; selected: string | null; select: (slug: string) => void }) {
  return (
    <div className="overflow-x-auto rounded-card border border-edge">
      <table className="w-full text-body">
        <caption className="sr-only">Every ticker with its price, moves, 90-day sparkline, forecast target and status</caption>
        <thead className="hidden md:table-header-group">
          <tr className="text-left text-small text-muted">
            <th className="px-4 py-2.5 font-normal">Ticker</th>
            <th className="px-3 py-2.5 text-right font-normal">Price</th>
            <th className="px-3 py-2.5 text-right font-normal">1 day</th>
            <th className="px-3 py-2.5 text-right font-normal">7 days</th>
            <th className="px-3 py-2.5 text-right font-normal">30 days</th>
            <th className="px-3 py-2.5 font-normal">90 days</th>
            <th className="px-3 py-2.5 text-right font-normal">Off high</th>
            <th className="px-3 py-2.5 text-right font-normal">4-week target</th>
            <th className="px-4 py-2.5 font-normal">Status</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((t) => {
            const active = t.slug === selected
            return (
              <tr key={t.slug} aria-selected={active} onClick={() => select(t.slug)} className={`cursor-pointer border-t border-rule first:border-t-0 md:first:border-t ${active ? 'bg-active/60' : 'hover:bg-raised'}`}>
                <td className="px-4 py-2.5">
                  <button type="button" onClick={(e) => { e.stopPropagation(); select(t.slug) }} className="text-left">
                    <span className="font-mono font-medium text-ink">{t.ticker}</span>
                    {t.drifted ? <span title="A later wave was about something else" className="ml-1.5 text-small text-muted">⚑</span> : null}
                    {t.live ? <span className="ml-1.5 text-small font-medium text-observed">New</span> : null}
                    <span translate="no" className="block max-w-[200px] truncate text-small text-muted">
                      {t.query}{t.kind ? ` · ${KIND_LABEL[t.kind]}` : ''}
                    </span>
                  </button>
                  <div className="mt-1.5 flex items-center gap-3 md:hidden">
                    <span className="text-ink num">{formatPrice(t.price)}</span>
                    <Move change={t.change['7d']} />
                    <StatusPill status={t.status} />
                  </div>
                </td>
                <td className="hidden px-3 py-2.5 text-right text-ink md:table-cell num">{formatPrice(t.price)}</td>
                <td className="hidden px-3 py-2.5 text-right md:table-cell"><Move change={t.change['1d']} /></td>
                <td className="hidden px-3 py-2.5 text-right md:table-cell"><Move change={t.change['7d']} /></td>
                <td className="hidden px-3 py-2.5 text-right md:table-cell"><Move change={t.change['30d']} /></td>
                <td className="hidden px-3 py-2.5 md:table-cell">
                  <Sparkline values={t.spark} muted={t.status === 'Halted'} label={`${t.ticker} over 90 days, high ${formatPrice(t.high_90d)}`} />
                </td>
                <td className="hidden px-3 py-2.5 text-right text-muted md:table-cell num">{t.off_high_pct === null ? '—' : `${formatNumber(t.off_high_pct, 0)}%`}</td>
                <td className="hidden px-3 py-2.5 text-right md:table-cell num">
                  {t.forecast ? <span className="text-ink">{formatPrice(t.forecast.target)}</span> : <span className="text-muted">—</span>}
                </td>
                <td className="hidden px-4 py-2.5 md:table-cell"><StatusPill status={t.status} /></td>
              </tr>
            )
          })}
          {!rows.length ? (
            <tr><td colSpan={9} className="px-4 py-6 text-muted">No ticker matches this filter.</td></tr>
          ) : null}
        </tbody>
      </table>
    </div>
  )
}

function Attention({ board, select }: { board: Board; select: (slug: string) => void }) {
  const rows = board.tickers.filter((t) => t.league).toSorted((a, b) => b.league!.attention_share_pct - a.league!.attention_share_pct).slice(0, 10)
  if (!rows.length) return null
  const max = rows[0].league!.attention_share_pct
  return (
    <Card title="All-time attention">
      <p className="-mt-2 mb-4 text-small text-muted">Each term&rsquo;s share of all searches for every listed term since 2004, measured on one scale. A market cap, of sorts.</p>
      <ol className="flex flex-col gap-2.5">
        {rows.map((t, i) => (
          <li key={t.slug}>
            <button type="button" onClick={() => select(t.slug)} className="grid w-full grid-cols-[minmax(0,1fr)_52px] items-center gap-x-3 text-left">
              <span className="min-w-0">
                <span className="flex items-baseline gap-2">
                  <span className="font-mono text-small font-medium text-ink">{t.ticker}</span>
                  <span translate="no" className="truncate text-small text-muted">{t.query}</span>
                </span>
                <span className="mt-1 block h-1.5 rounded-full" style={{ width: `${Math.max(1.5, (100 * t.league!.attention_share_pct) / max)}%`, background: i === 0 ? '#0038a8' : '#b9bbbe' }} />
              </span>
              <span className="text-right text-body text-ink num">{formatNumber(t.league!.attention_share_pct, 1)}%</span>
            </button>
          </li>
        ))}
      </ol>
    </Card>
  )
}

function Ipo({ board }: { board: Board }) {
  const navigate = useNavigate()
  const rows = board.discoveries.slice(0, 8)
  return (
    <Card title="IPO watch">
      <p className="-mt-2 mb-3 text-small text-muted">
        Words Filipinos suddenly started looking up (&ldquo;___ meaning&rdquo;, &ldquo;___ in tagalog&rdquo;), from Google&rsquo;s rising searches. Many are English words in the news; a few are new slang.
      </p>
      {rows.length ? (
        <ul className="divide-y divide-rule">
          {rows.map((d) => (
            <li key={d.term} className="flex items-center justify-between gap-3 py-2">
              <span className="min-w-0">
                <span translate="no" className="block truncate text-body text-ink">{d.term}</span>
                <span className="block truncate text-small text-muted" title={d.seen_in.join(', ')}>{d.seen_in[0]}{d.seen_in.length > 1 ? ` and ${d.seen_in.length - 1} more` : ''}</span>
              </span>
              <span className="flex flex-none items-center gap-3">
                <span className="text-small text-positive num"><span aria-hidden className="mr-1 text-[9px]">▲</span>{d.growth_pct >= 5000 ? 'Breakout' : `+${d.growth_pct.toLocaleString('en-PH')}%`}</span>
                <button type="button" onClick={() => navigate(`/search?q=${encodeURIComponent(d.term)}`)} className="h-7 rounded-control border border-control px-2.5 text-small font-medium text-ink hover:bg-raised">
                  List it
                </button>
              </span>
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-small text-muted">No rising lookups in the last scan.</p>
      )}
    </Card>
  )
}

export function Market() {
  const { data, error, mutate } = useMarket()
  const [params, setParams] = useSearchParams()
  const board = data?.board ?? null
  const sort = (['price', 'move', 'name'].includes(params.get('sort') ?? '') ? params.get('sort') : 'price') as Sort
  const show = (['all', 'trading', 'halted'].includes(params.get('show') ?? '') ? params.get('show') : 'all') as Show
  const update = (key: string, value: string, fallback: string) =>
    setParams((p) => {
      if (value === fallback) p.delete(key)
      else p.set(key, value)
      return p
    }, { replace: true, preventScrollReset: true })
  const rows = board ? arrange(board.tickers, sort, show) : []
  const selectedSlug = params.get('t') ?? board?.tickers[0]?.slug ?? null
  const selected = board?.tickers.find((t) => t.slug === selectedSlug) ?? board?.tickers[0] ?? null
  const select = (slug: string) => {
    update('t', slug, '')
    document.getElementById('detail')?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
  }

  const composite = board?.composite ?? []
  const level = composite[composite.length - 1]?.[1]
  const weekAgo = composite[composite.length - 8]?.[1]
  const counts = board?.counts

  return (
    <>
      <TitleRow
        title="Market"
        line="Every term as a ticker. A price is the term’s 7-day average search interest in the Philippines, on one scale shared by every ticker: 100 is the busiest week of any listed term in the last 90 days."
        action={
          board ? (
            <p className="text-small text-muted">
              {data?.refreshing ? 'Updating from Google Trends… ' : ''}Data to {formatDay(board.as_of)}
            </p>
          ) : null
        }
      />
      {error ? (
        <ErrorNote
          message={error instanceof ApiError && error.status === 404 ? 'No market board yet. Run scripts/refresh_market.py, or start the server with deploy.bat to build it.' : 'Couldn’t load the market.'}
          onRetry={() => mutate()}
        />
      ) : null}
      {data?.error ? <ErrorNote message={`The last refresh failed: ${data.error}`} /> : null}
      {!board && !error ? (
        <div className="flex flex-col gap-6"><Bar className="h-[110px] w-full" /><Bar className="h-[300px] w-full" /><Bar className="h-[600px] w-full" /></div>
      ) : null}
      {board && counts ? (
        <>
          <KpiStrip
            items={[
              {
                label: 'Composite',
                value: formatNumber(level, 1),
                caption: weekAgo ? <Move change={[level - weekAgo, 100 * (level / weekAgo - 1)]} /> : '100 on day one',
              },
              { label: 'Rallying', value: counts.Rallying, caption: 'Up 25% or more in 7 days' },
              { label: 'Sliding', value: counts.Sliding, caption: 'Down 25% or more in 7 days' },
              { label: 'Halted', value: counts.Halted, caption: `Too quiet to trade, of ${plural(board.tickers.length, 'ticker')}` },
            ]}
          />
          <div className="mt-6 grid gap-6 xl:grid-cols-[minmax(0,1fr)_384px]">
            <Composite board={board} />
            <Movers board={board} select={select} />
          </div>
          <div className="mt-6">{selected ? <Detail t={selected} asOf={board.as_of} /> : null}</div>
          <div className="mt-6 grid gap-6 xl:grid-cols-[minmax(0,1fr)_384px]">
            <section className="min-w-0">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
                <h2 className="text-section font-semibold text-ink">Board</h2>
                <div className="flex flex-wrap gap-2">
                  <Segmented label="Show" value={show} onChange={(v) => update('show', v, 'all')} options={[{ value: 'all', label: 'All' }, { value: 'trading', label: 'Trading' }, { value: 'halted', label: 'Halted' }]} />
                  <Segmented label="Sort by" value={sort} onChange={(v) => update('sort', v, 'price')} options={[{ value: 'price', label: 'Price' }, { value: 'move', label: '7-day move' }, { value: 'name', label: 'Ticker' }]} />
                </div>
              </div>
              <BoardTable rows={rows} selected={selected?.slug ?? null} select={select} />
            </section>
            <div className="flex min-w-0 flex-col gap-6">
              <Attention board={board} select={select} />
              <Ipo board={board} />
            </div>
          </div>
          <Card className="mt-6" title="How to read the market">
            <ul className="grid max-w-[980px] gap-x-8 gap-y-2 text-body text-muted md:grid-cols-2">
              <li><span className="font-medium text-ink">Not real time.</span> Google publishes daily values a day or two late, and the board refreshes once a day.</li>
              <li><span className="font-medium text-ink">One scale.</span> Tickers are pulled five at a time with {board.anchor ?? 'one anchor term'} in every batch, then aligned on it, so prices compare across terms.</li>
              <li><span className="font-medium text-ink">Small bases.</span> A move from under 0.5 is shown in points, not percent: from 0.1 to 0.4 is not a 300% rally.</li>
              <li><span className="font-medium text-ink">A search term is not a trend.</span> ⚑ marks a term whose later searches were about something else (a casino, a person). Its price counts both.</li>
              <li><span className="font-medium text-ink">Targets are forecasts.</span> In backtests the ensemble beats &ldquo;no change&rdquo; by about 12% at this horizon, and no model foresees a rise before it starts.</li>
              <li><span className="font-medium text-ink">Halted</span> means under Google&rsquo;s reporting threshold for 90 days, not delisted: a term can come back.</li>
            </ul>
          </Card>
        </>
      ) : null}
    </>
  )
}
