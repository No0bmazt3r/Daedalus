import { useCallback, useEffect, useRef, useState, type KeyboardEvent } from 'react'
import { TabError } from '../errors/TabError'
import { toFailure, type LoadFailure } from '../errors/ErrorPage'
import { ChevronLeft, ChevronRight, ChevronUp, ChevronDown, RefreshCw, X, ArrowDownUp, Table2, Copy, Check } from 'lucide-react'
import { Skeleton } from '../ui/skeleton'
import { readLogTable, type LogPage } from '../../lib/systemClient'
import { findRow } from '../../lib/findRow'

/**
 * Raw row viewer for the stores Daedalus owns.
 *
 * The audit trail is only useful if you can look at it. `trace(query_id)`
 * answers "prove this one response was grounded"; this answers "show me
 * everything that has been recorded right now".
 *
 * Read-only in the strict sense — the backend opens every connection
 * `mode=ro` and only serves tables on an allowlist, so this cannot reach
 * `model_endpoints` (API keys) or `sqlite_master`.
 *
 * This is the pane body only. It fills whatever it is given and carries no
 * window chrome of its own: browsing rows is navigation, so it renders in the
 * main content area from a route, the way a chat does — not in a modal
 * floating over one.
 */

const PAGE_SIZE = 50

function cellText(value: unknown): string {
  if (value === null || value === undefined) return '∅'
  if (typeof value === 'string') return value
  return JSON.stringify(value)
}

/** ISO timestamps are unreadable at a glance in a dense grid. */
function isTimestamp(column: string, value: unknown): boolean {
  return typeof value === 'string' && /^\d{4}-\d{2}-\d{2}T/.test(value) && /_at$|^timestamp$/.test(column)
}

/** A JSON object or array stored as text, pretty-printed; anything else as is. */
function prettyValue(value: unknown): { text: string; code: boolean } {
  if (typeof value === 'string') {
    const t = value.trim()
    if (t.startsWith('{') || t.startsWith('[')) {
      try { return { text: JSON.stringify(JSON.parse(t), null, 2), code: true } } catch { /* plain text */ }
    }
    return { text: value, code: false }
  }
  if (typeof value === 'object' && value !== null) return { text: JSON.stringify(value, null, 2), code: true }
  return { text: String(value), code: false }
}

/** Copy one value; the tick says it worked, since nothing else on screen changes. */
function CopyButton({ text }: { text: string }) {
  const [done, setDone] = useState(false)
  return (
    <button
      type="button"
      aria-label="Copy value"
      title="Copy"
      onClick={() => {
        void navigator.clipboard?.writeText(text).then(() => {
          setDone(true)
          setTimeout(() => setDone(false), 1200)
        })
      }}
      className="shrink-0 p-1 rounded theme-text-muted hover:theme-text opacity-0 group-hover:opacity-100 focus-visible:opacity-100 transition-opacity"
    >
      {done ? <Check size={12} className="theme-accent" /> : <Copy size={12} />}
    </button>
  )
}

export function StoreBrowser({ store, table, minimized = false }: {
  store: string
  table: string
  /** The window is set aside; row detail takes focus again when it returns. */
  minimized?: boolean
}) {
  const [page, setPage] = useState<LogPage | null>(null)
  const [offset, setOffset] = useState(0)
  const [newestFirst, setNewestFirst] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [error, setError] = useState<LoadFailure | null>(null)
  const [expanded, setExpanded] = useState<Record<string, unknown> | null>(null)

  // Landing on a different table must not keep the previous one's page offset,
  // or a small table opens on an empty page. Reset during render, on the change.
  const [shownTable, setShownTable] = useState(`${store}/${table}`)
  if (shownTable !== `${store}/${table}`) {
    setShownTable(`${store}/${table}`)
    setOffset(0)
    setExpanded(null)
  }

  // Busy while the page on screen is not the one asked for — derived, so a
  // first load and a page turn show it without an effect setting a flag.
  const wanted = `${store}/${table}/${offset}/${newestFirst}`
  const [loaded, setLoaded] = useState<string | null>(null)
  const busy = loaded !== wanted || refreshing

  // State is set only in the promise's callbacks, never before the request.
  const load = useCallback(
    () => readLogTable(store, table, { limit: PAGE_SIZE, offset, newestFirst })
      .then((next) => {
        setPage(next)
        setError(null)
      })
      .catch((e: unknown) => {
        setError(toFailure(e))
        setPage(null)
      })
      .finally(() => setLoaded(wanted)),
    [store, table, offset, newestFirst, wanted],
  )

  useEffect(() => {
    void load()
  }, [load])

  const refresh = () => {
    setRefreshing(true)
    void load().finally(() => setRefreshing(false))
  }

  // Auto-refresh the first page so it feels live.
  useEffect(() => {
    if (offset !== 0) return
    const timer = setInterval(() => void load(), 2000)
    return () => clearInterval(timer)
  }, [offset, load])

  // Row detail holds focus and handles its own keys, so they reach neither the
  // window behind it (Escape would close that too) nor get taken from the chat
  // box while this window sits beside it.
  const detailRef = useRef<HTMLDivElement>(null)
  const detailOpen = expanded !== null
  useEffect(() => {
    if (detailOpen && !minimized) detailRef.current?.focus()
  }, [detailOpen, minimized])

  const onDetailKey = (e: KeyboardEvent) => {
    if (e.key === 'Escape') setExpanded(null)
    else if (e.key === 'ArrowUp') stepRow(-1)
    else if (e.key === 'ArrowDown') stepRow(1)
    else return
    e.preventDefault()
    e.stopPropagation()
  }

  // Looked up rather than stored: the page refreshes every 2s, and a new row
  // on top would shift a stored index onto a different row.
  const rowIndex = expanded && page ? findRow(page.rows, page.columns, expanded) : -1
  function stepRow(delta: number) {
    const next = page?.rows[rowIndex + delta]
    if (rowIndex >= 0 && next) setExpanded(next)
  }

  const shown = page?.rows.length ?? 0
  const total = page?.total ?? 0
  const canPrev = offset > 0
  const canNext = offset + PAGE_SIZE < total

  return (
    <div className="relative flex flex-col h-full min-h-0">
      {/* Header */}
      <div className="flex items-center justify-between gap-3 px-4 py-2.5 border-b theme-border text-xs shrink-0">
        <div className="flex items-center gap-3 min-w-0">
          <Table2 size={14} className="theme-accent shrink-0" />
          <span className="font-mono truncate">
            <span className="theme-text-muted">{store}</span>
            <span className="theme-text-muted mx-1">/</span>
            {table}
          </span>
          <span className="text-[10px] px-1.5 py-0.5 rounded border theme-border theme-text-muted uppercase tracking-wide shrink-0">
            read-only
          </span>
          <span className="theme-text-muted shrink-0">
            {total > 0
              ? `${offset + 1}–${offset + shown} of ${total.toLocaleString()}`
              : 'no rows'}
          </span>

          {page?.redacted_columns?.length ? (
            <span 
              className="text-[10px] px-1.5 py-0.5 rounded border theme-border status-warn uppercase tracking-wide shrink-0"
              title={`Secret values hidden in: ${page.redacted_columns.join(', ')}`}
            >
              Masked
            </span>
          ) : null}
        </div>
        <div className="flex items-center gap-1 shrink-0">
          <button
            onClick={() => setNewestFirst((v) => !v)}
            title={newestFirst ? 'Newest first' : 'Oldest first'}
            className="flex items-center gap-1 px-2 py-1 rounded-md theme-text-muted hover:theme-text hover:bg-[color-mix(in_srgb,var(--text-main)_9%,transparent)]"
          >
            <ArrowDownUp size={12} />
            {newestFirst ? 'Newest' : 'Oldest'}
          </button>
          <button
            onClick={refresh}
            disabled={busy}
            aria-label="Refresh"
            className="p-1.5 rounded-md theme-text-muted hover:theme-text hover:bg-[color-mix(in_srgb,var(--text-main)_9%,transparent)] disabled:opacity-40"
          >
            <RefreshCw size={14} className={busy ? 'animate-spin' : ''} />
          </button>
          <button
            onClick={() => setOffset((o) => Math.max(0, o - PAGE_SIZE))}
            disabled={!canPrev}
            aria-label="Previous page"
            className="p-1 rounded-md theme-text-muted hover:theme-text hover:bg-[color-mix(in_srgb,var(--text-main)_9%,transparent)] disabled:opacity-30"
          >
            <ChevronLeft size={14} />
          </button>
          <button
            onClick={() => setOffset((o) => o + PAGE_SIZE)}
            disabled={!canNext}
            aria-label="Next page"
            className="p-1 rounded-md theme-text-muted hover:theme-text hover:bg-[color-mix(in_srgb,var(--text-main)_9%,transparent)] disabled:opacity-30"
          >
            <ChevronRight size={14} />
          </button>
        </div>
      </div>

      {/* Rows */}
      <div className="flex-1 overflow-auto no-scrollbar min-h-0">
        {/* The table cannot be read: the window's body is the error page. */}
        {error && (
          <TabError
            code={error.status}
            detail={error.message}
            what={`The ${store} / ${table} table could not be read.`}
            onRetry={() => void load()}
          />
        )}

        {/* A null page rendered nothing, so opening a table looked like an
            empty table until the rows arrived. */}
        {!error && !page && (
          <div className="p-4 space-y-2" role="status" aria-busy="true" aria-live="polite">
            <span className="sr-only">Loading rows</span>
            <Skeleton className="h-6 w-full" />
            {Array.from({ length: 8 }).map((_, i) => (
              <Skeleton key={i} className="h-4 w-full" />
            ))}
          </div>
        )}

        {!error && page && page.rows.length === 0 && (
          <div className="p-8 text-center text-sm theme-text-muted">
            This table is empty.
          </div>
        )}

        {!error && page && page.rows.length > 0 && (
          <table className="w-full text-xs border-collapse">
            <thead className="sticky top-0 theme-card">
              <tr className="border-b theme-border">
                {page.columns.map((col) => (
                  <th
                    key={col}
                    className="text-center font-medium px-3 py-2 whitespace-nowrap theme-text-muted"
                  >
                    {col}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {page.rows.map((row, i) => (
                <tr
                  key={i}
                  onClick={() => setExpanded(row)}
                  className="border-b theme-border/40 hover:bg-[color-mix(in_srgb,var(--text-main)_9%,transparent)] cursor-pointer"
                >
                  {page.columns.map((col) => {
                    const text = cellText(row[col])
                    return (
                      <td
                        key={col}
                        title={text}
                        className={`px-3 py-1.5 align-top text-center max-w-[22rem] truncate font-mono ${
                          row[col] === null ? 'opacity-30' : ''
                        }`}
                      >
                        {isTimestamp(col, row[col])
                          ? text.replace('T', ' ').slice(0, 19)
                          : text}
                      </td>
                    )
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* One row, in full. A transcript or a stack trace is unreadable in a
          truncated cell, and widening the column would ruin every other. */}
      {expanded && (
        <div
          className="absolute inset-0 z-10 flex items-center justify-center p-8 bg-black/70"
          onClick={() => setExpanded(null)}
        >
          <div
            ref={detailRef}
            role="dialog"
            aria-label="Row detail"
            tabIndex={-1}
            onKeyDown={onDetailKey}
            onClick={(e) => e.stopPropagation()}
            className="outline-none w-full max-w-2xl max-h-[80vh] overflow-y-auto theme-card theme-border border rounded-xl shadow-2xl"
          >
            {/* Header: which row this is, with a way to the next one, so
                reading a table row by row is not open-close-open. */}
            <div className="sticky top-0 z-10 flex items-center gap-2 px-5 py-3 border-b theme-border theme-card">
              <div className="flex-1 min-w-0">
                <div className="text-sm font-medium">Row detail</div>
                <div className="text-[11px] theme-text-muted font-mono truncate">
                  {table}
                  {rowIndex >= 0 && ` · row ${offset + rowIndex + 1} of ${page?.total ?? '?'}`}
                </div>
              </div>
              <button
                onClick={() => stepRow(-1)}
                aria-disabled={rowIndex <= 0}
                aria-label="Previous row"
                title="Previous row (↑)"
                className="p-1 rounded-md theme-text-muted hover:theme-text hover:bg-[color-mix(in_srgb,var(--text-main)_9%,transparent)] aria-disabled:opacity-30"
              >
                <ChevronUp size={14} />
              </button>
              <button
                onClick={() => stepRow(1)}
                aria-disabled={rowIndex < 0 || rowIndex >= shown - 1}
                aria-label="Next row"
                title="Next row (↓)"
                className="p-1 rounded-md theme-text-muted hover:theme-text hover:bg-[color-mix(in_srgb,var(--text-main)_9%,transparent)] aria-disabled:opacity-30"
              >
                <ChevronDown size={14} />
              </button>
              <button
                onClick={() => setExpanded(null)}
                aria-label="Close row detail"
                title="Close (Esc)"
                className="p-1 rounded-md theme-text-muted hover:theme-text hover:bg-[color-mix(in_srgb,var(--text-main)_9%,transparent)]"
              >
                <X size={14} />
              </button>
            </div>

            {(() => {
              const entries = Object.entries(expanded)
              const filled = entries.filter(([, v]) => v !== null && v !== undefined && v !== '')
              const empty = entries.filter(([, v]) => v === null || v === undefined || v === '')
              return (
                <div className="px-5 py-3">
                  <dl className="divide-y theme-border">
                    {filled.map(([key, value]) => {
                      const { text, code } = prettyValue(value)
                      const shownText = isTimestamp(key, value) ? text.replace('T', ' ').slice(0, 19) : text
                      // Long text and JSON get the full width under their
                      // label; short values sit beside it, like a form.
                      const block = code || text.length > 60 || text.includes('\n')
                      return (
                        <div
                          key={key}
                          className={`group py-2 text-xs ${block ? 'flex flex-col gap-1' : 'grid grid-cols-[10rem_1fr_auto] gap-3 items-baseline'}`}
                        >
                          <dt className="flex items-center justify-between gap-2 theme-text-muted font-mono truncate" title={key}>
                            <span className="truncate">{key}</span>
                            {block && <CopyButton text={text} />}
                          </dt>
                          <dd
                            title={shownText !== text ? text : undefined}
                            className={
                              code
                                ? 'font-mono whitespace-pre overflow-x-auto rounded-md p-2.5 bg-[color-mix(in_srgb,var(--text-main)_5%,transparent)]'
                                : block
                                  ? 'whitespace-pre-wrap break-words leading-relaxed text-[13px]'
                                  : 'font-mono break-all'
                            }
                          >
                            {shownText}
                          </dd>
                          {!block && <CopyButton text={text} />}
                        </div>
                      )
                    })}
                  </dl>
                  {/* Empty fields are noise when reading a row, but knowing
                      which ones are empty is still worth one line. */}
                  {empty.length > 0 && (
                    <p className="mt-3 pt-3 border-t theme-border text-[11px] theme-text-muted">
                      <span className="opacity-70">Empty: </span>
                      <span className="font-mono">{empty.map(([k]) => k).join(', ')}</span>
                    </p>
                  )}
                </div>
              )
            })()}
          </div>
        </div>
      )}
    </div>
  )
}
