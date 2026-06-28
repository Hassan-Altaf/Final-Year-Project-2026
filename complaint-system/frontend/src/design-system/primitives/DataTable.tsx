import { ChevronDown, ChevronUp, ChevronsUpDown } from 'lucide-react'
import { useMemo, useState, type ReactNode } from 'react'

import { cn } from '@/shared/utils/cn'

import { Button } from './Button'
import { EmptyState } from './EmptyState'
import { Skeleton } from './Skeleton'
import { Table, TBody, TD, TH, THead, TR } from './Table'

export interface Column<T> {
  /** Unique key; if `accessor` is omitted, used to read row[key]. */
  key: string
  header: ReactNode
  /** Custom cell renderer. */
  render?: (row: T) => ReactNode
  /** Value accessor used for sorting (and default rendering). */
  accessor?: (row: T) => string | number
  sortable?: boolean
  className?: string
  align?: 'left' | 'right' | 'center'
}

export interface DataTableProps<T> {
  columns: Column<T>[]
  data: T[]
  rowKey: (row: T) => string
  loading?: boolean
  /** Rows per page; pagination is hidden when data fits one page. */
  pageSize?: number
  emptyTitle?: string
  emptyDescription?: string
  onRowClick?: (row: T) => void
  className?: string
}

type SortState = { key: string; dir: 'asc' | 'desc' } | null

/**
 * Generic, typed data table with client-side sorting and pagination.
 * Shows skeleton rows while loading and an EmptyState when there is no data.
 */
export function DataTable<T>({
  columns,
  data,
  rowKey,
  loading = false,
  pageSize = 8,
  emptyTitle = 'No records found',
  emptyDescription,
  onRowClick,
  className,
}: DataTableProps<T>) {
  const [sort, setSort] = useState<SortState>(null)
  const [page, setPage] = useState(0)

  const sorted = useMemo(() => {
    if (!sort) return data
    const col = columns.find((c) => c.key === sort.key)
    if (!col?.accessor) return data
    const accessor = col.accessor
    return [...data].sort((a, b) => {
      const av = accessor(a)
      const bv = accessor(b)
      if (av < bv) return sort.dir === 'asc' ? -1 : 1
      if (av > bv) return sort.dir === 'asc' ? 1 : -1
      return 0
    })
  }, [data, sort, columns])

  const pageCount = Math.max(1, Math.ceil(sorted.length / pageSize))
  const safePage = Math.min(page, pageCount - 1)
  const pageRows = sorted.slice(safePage * pageSize, safePage * pageSize + pageSize)

  const toggleSort = (key: string) => {
    setPage(0)
    setSort((prev) => {
      if (prev?.key !== key) return { key, dir: 'asc' }
      if (prev.dir === 'asc') return { key, dir: 'desc' }
      return null
    })
  }

  const alignClass = (align?: Column<T>['align']) =>
    align === 'right' ? 'text-right' : align === 'center' ? 'text-center' : 'text-left'

  if (!loading && data.length === 0) {
    return <EmptyState title={emptyTitle} description={emptyDescription} />
  }

  return (
    <div className={cn('rounded-xl border border-border bg-card', className)}>
      <Table>
        <THead>
          <TR className="hover:bg-transparent">
            {columns.map((col) => {
              const isSorted = sort?.key === col.key
              return (
                <TH key={col.key} className={cn(alignClass(col.align), col.className)}>
                  {col.sortable ? (
                    <button
                      type="button"
                      onClick={() => toggleSort(col.key)}
                      className="inline-flex items-center gap-1 rounded text-xs font-semibold uppercase tracking-wide text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                      aria-label={`Sort by ${typeof col.header === 'string' ? col.header : col.key}`}
                    >
                      {col.header}
                      {isSorted ? (
                        sort?.dir === 'asc' ? (
                          <ChevronUp className="h-3.5 w-3.5" />
                        ) : (
                          <ChevronDown className="h-3.5 w-3.5" />
                        )
                      ) : (
                        <ChevronsUpDown className="h-3.5 w-3.5 opacity-50" />
                      )}
                    </button>
                  ) : (
                    col.header
                  )}
                </TH>
              )
            })}
          </TR>
        </THead>
        <TBody>
          {loading
            ? Array.from({ length: Math.min(pageSize, 5) }).map((_, i) => (
                <TR key={`sk-${i}`} className="hover:bg-transparent">
                  {columns.map((col) => (
                    <TD key={col.key}>
                      <Skeleton className="h-4 w-2/3" />
                    </TD>
                  ))}
                </TR>
              ))
            : pageRows.map((row) => (
                <TR
                  key={rowKey(row)}
                  onClick={onRowClick ? () => onRowClick(row) : undefined}
                  className={onRowClick ? 'cursor-pointer' : undefined}
                >
                  {columns.map((col) => {
                    const content = col.render
                      ? col.render(row)
                      : col.accessor
                        ? String(col.accessor(row))
                        : String((row as Record<string, unknown>)[col.key] ?? '')
                    return (
                      <TD key={col.key} className={cn(alignClass(col.align), col.className)}>
                        {content}
                      </TD>
                    )
                  })}
                </TR>
              ))}
        </TBody>
      </Table>

      {!loading && pageCount > 1 && (
        <div className="flex items-center justify-between gap-4 border-t border-border px-4 py-3 text-sm">
          <span className="text-muted-foreground">
            Page {safePage + 1} of {pageCount} · {sorted.length} records
          </span>
          <div className="flex gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={safePage === 0}
              onClick={() => setPage((p) => Math.max(0, p - 1))}
            >
              Previous
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={safePage >= pageCount - 1}
              onClick={() => setPage((p) => Math.min(pageCount - 1, p + 1))}
            >
              Next
            </Button>
          </div>
        </div>
      )}
    </div>
  )
}
