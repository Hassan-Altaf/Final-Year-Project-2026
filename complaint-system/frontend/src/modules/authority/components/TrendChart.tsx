/** Minimal dependency-free bar chart for the daily complaint trend. */
interface Props {
  data: { date: string; count: number }[]
}

export function TrendChart({ data }: Props) {
  if (data.length === 0) {
    return <p className="py-8 text-center text-sm text-muted-foreground">No activity in this window.</p>
  }
  const max = Math.max(1, ...data.map((d) => d.count))
  return (
    <div className="flex h-40 items-end gap-2">
      {data.map((d) => {
        const pct = Math.round((d.count / max) * 100)
        const label = new Date(d.date).toLocaleDateString(undefined, { weekday: 'short' })
        return (
          <div key={d.date} className="flex flex-1 flex-col items-center gap-1">
            <span className="text-xs font-medium text-muted-foreground">{d.count}</span>
            <div className="flex w-full flex-1 items-end">
              <div
                className="w-full rounded-t bg-primary/70 transition-all"
                style={{ height: `${Math.max(pct, 3)}%` }}
                title={`${d.date}: ${d.count}`}
              />
            </div>
            <span className="text-xs text-muted-foreground">{label}</span>
          </div>
        )
      })}
    </div>
  )
}
