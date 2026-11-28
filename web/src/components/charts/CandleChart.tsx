import { scaleLinear, scaleUtc } from 'd3-scale'
import { area, line } from 'd3-shape'
import { useMemo, useState } from 'react'
import { formatPrice, type Candle, type TickerForecast } from '../../lib/market'
import { useWidth } from './useWidth'

const MARGIN = { top: 10, right: 12, bottom: 26, left: 40 }
const DAY = 86_400_000
const UP = '#1e7b4f'
const DOWN = '#c4242a'
const FORECAST = '#a86f0c'
const at = (iso: string) => new Date(`${iso}T00:00:00Z`)
const tick = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' })
const long = new Intl.DateTimeFormat('en-PH', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' })

type Hover = { kind: 'candle'; candle: Candle } | { kind: 'forecast'; i: number }

/**
 * Weekly candles from daily search interest, with the four-week forecast after them.
 * Up weeks (close at or above open) are hollow green, down weeks filled red, so direction never
 * rests on colour alone. The forecast is the ensemble's median (dashed) inside its 80% range.
 */
export function CandleChart({ candles, forecast, label, height = 260 }: { candles: Candle[]; forecast: TickerForecast | null; label: string; height?: number }) {
  const [ref, width] = useWidth<HTMLDivElement>()
  const [hover, setHover] = useState<Hover | null>(null)

  const g = useMemo(() => {
    const t0 = at(candles[0][0])
    const lastWeekEnd = new Date(+at(candles[candles.length - 1][0]) + 7 * DAY)
    const t1 = forecast ? new Date(+at(forecast.dates[forecast.dates.length - 1]) + DAY) : lastWeekEnd
    const top = Math.max(1, ...candles.map((c) => c[2]), ...(forecast?.q90 ?? []))
    const x = scaleUtc().domain([t0, t1]).range([MARGIN.left, Math.max(MARGIN.left + 10, width - MARGIN.right)])
    const y = scaleLinear().domain([0, top]).nice(4)
    const ticks = y.ticks(4)
    y.domain([0, Math.max(ticks[ticks.length - 1], top) * 1.04]).range([height - MARGIN.bottom, MARGIN.top])
    const weekWidth = x(new Date(+t0 + 7 * DAY)) - x(t0)
    const xTicks = x.ticks(Math.max(3, Math.min(8, Math.floor(width / 110))))
    return { x, y, ticks, xTicks, body: Math.max(3, Math.min(18, weekWidth * 0.62)), lastWeekEnd }
  }, [candles, forecast, width, height])

  const { x, y } = g
  const fx = (i: number) => x(new Date(+at(forecast!.dates[i]) + DAY / 2))
  const band = forecast
    ? area<number>().x((_, i) => fx(i)).y0((_, i) => y(forecast.q10[i])).y1((_, i) => y(forecast.q90[i]))(forecast.q50)
    : null
  const median = forecast ? line<number>().x((_, i) => fx(i)).y((v) => y(v))(forecast.q50) : null

  function onMove(event: React.PointerEvent<SVGSVGElement>) {
    const box = event.currentTarget.getBoundingClientRect()
    const t = +x.invert(event.clientX - box.left)
    if (forecast && t >= +g.lastWeekEnd) {
      const i = Math.round((t - +at(forecast.dates[0])) / DAY)
      setHover({ kind: 'forecast', i: Math.max(0, Math.min(forecast.dates.length - 1, i)) })
      return
    }
    const i = Math.floor((t - +at(candles[0][0])) / (7 * DAY))
    setHover({ kind: 'candle', candle: candles[Math.max(0, Math.min(candles.length - 1, i))] })
  }

  const hoverX = hover?.kind === 'candle' ? x(new Date(+at(hover.candle[0]) + 3.5 * DAY)) : hover ? fx(hover.i) : 0

  return (
    <div ref={ref} className="relative w-full">
      <svg width={width} height={height} role="img" aria-label={label} onPointerMove={onMove} onPointerLeave={() => setHover(null)} className="block touch-pan-y select-none">
        {g.ticks.map((t) => (
          <g key={t}>
            <line x1={MARGIN.left} x2={width - MARGIN.right} y1={y(t)} y2={y(t)} stroke={t === 0 ? '#c9cbce' : '#ececed'} />
            <text x={MARGIN.left - 8} y={y(t)} dy="0.32em" textAnchor="end" className="fill-muted text-[11px] num">{t}</text>
          </g>
        ))}
        {g.xTicks.map((t, i) => (
          <text key={+t} x={x(t)} y={height - 8} textAnchor={i === 0 ? 'start' : 'middle'} className="fill-muted text-[11px]">{tick.format(t)}</text>
        ))}
        {forecast ? (
          <>
            <rect x={x(g.lastWeekEnd)} y={MARGIN.top} width={Math.max(0, width - MARGIN.right - x(g.lastWeekEnd))} height={height - MARGIN.bottom - MARGIN.top} fill="#a86f0c" opacity={0.04} />
            <path d={band ?? ''} fill={FORECAST} opacity={0.16} />
            <path d={median ?? ''} fill="none" stroke={FORECAST} strokeWidth={2} strokeDasharray="5 4" />
            <text x={x(g.lastWeekEnd) + 6} y={MARGIN.top + 12} className="text-[12px] font-medium" fill={FORECAST}>Forecast</text>
          </>
        ) : null}
        {candles.map((c) => {
          const [start, o, h, l, close] = c
          const cx = x(new Date(+at(start) + 3.5 * DAY))
          const up = close >= o
          const color = up ? UP : DOWN
          const yTop = y(Math.max(o, close))
          const bodyHeight = Math.max(1.5, Math.abs(y(o) - y(close)))
          return (
            <g key={start}>
              <line x1={cx} x2={cx} y1={y(h)} y2={y(l)} stroke={color} strokeWidth={1} />
              <rect
                x={cx - g.body / 2 + (up ? 0.75 : 0)}
                y={yTop + (up ? 0.75 : 0)}
                width={g.body - (up ? 1.5 : 0)}
                height={Math.max(1, bodyHeight - (up ? 1.5 : 0))}
                rx={1.5}
                fill={up ? '#ffffff' : color}
                stroke={color}
                strokeWidth={up ? 1.5 : 0}
              />
            </g>
          )
        })}
        {hover ? <line x1={hoverX} x2={hoverX} y1={MARGIN.top} y2={height - MARGIN.bottom} stroke="#9a9c9e" strokeWidth={1} pointerEvents="none" /> : null}
      </svg>
      {/* The tooltip floats over the chart, so it keeps a shadow. taste-skill-ignore */}
      {hover ? (
        <div
          className="pointer-events-none absolute top-1 z-10 rounded-control bg-primary px-2.5 py-1.5 text-small text-white shadow-[0_4px_16px_rgba(0,0,0,0.18)] num"
          style={hoverX > width / 2 ? { right: width - hoverX + 10 } : { left: hoverX + 10 }}
        >
          {hover.kind === 'candle' ? (
            <>
              <div className="text-[#c9cbce]">Week of {long.format(at(hover.candle[0]))}</div>
              <div>Open {formatPrice(hover.candle[1])} · Close {formatPrice(hover.candle[4])}</div>
              <div>High {formatPrice(hover.candle[2])} · Low {formatPrice(hover.candle[3])}</div>
            </>
          ) : (
            <>
              <div className="text-[#c9cbce]">Forecast for {long.format(at(forecast!.dates[hover.i]))}</div>
              <div>Median {formatPrice(forecast!.q50[hover.i])}</div>
              <div>80% range {formatPrice(forecast!.q10[hover.i])} to {formatPrice(forecast!.q90[hover.i])}</div>
            </>
          )}
        </div>
      ) : null}
    </div>
  )
}

export function CandleLegend({ forecast }: { forecast: boolean }) {
  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-small text-muted">
      <span className="flex items-center gap-1.5"><span className="inline-block h-3 w-2 rounded-[2px] border-[1.5px]" style={{ borderColor: UP }} />Up week</span>
      <span className="flex items-center gap-1.5"><span className="inline-block h-3 w-2 rounded-[2px]" style={{ background: DOWN }} />Down week</span>
      {forecast ? (
        <span className="flex items-center gap-1.5">
          <svg width="18" height="10" aria-hidden><rect width="18" height="10" fill={FORECAST} opacity={0.16} /><path d="M0 5h18" stroke={FORECAST} strokeWidth="2" strokeDasharray="5 4" /></svg>
          Forecast median, 80% range
        </span>
      ) : null}
    </div>
  )
}
