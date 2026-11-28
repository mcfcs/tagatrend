/** 90 days of price in a table cell: a 1.5px line on its own min-max, the last value dotted. */
export function Sparkline({ values, label, muted = false, width = 112, height = 28 }: { values: number[]; label: string; muted?: boolean; width?: number; height?: number }) {
  if (values.length < 2) return null
  const lo = Math.min(...values)
  const hi = Math.max(...values)
  const span = hi - lo || 1
  const pad = 3
  const x = (i: number) => pad + (i * (width - 2 * pad)) / (values.length - 1)
  const y = (v: number) => height - pad - ((v - lo) * (height - 2 * pad)) / span
  const d = values.map((v, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join('')
  const color = muted ? '#9a9c9e' : '#0038a8'
  const last = values.length - 1
  return (
    <svg width={width} height={height} role="img" aria-label={label} className="block">
      <path d={d} fill="none" stroke={color} strokeWidth={1.5} strokeLinejoin="round" />
      <circle cx={x(last)} cy={y(values[last])} r={2.5} fill={color} stroke="#fff" strokeWidth={1} />
    </svg>
  )
}
