import { useState } from 'react'
import { PanelLeftClose, PanelLeftOpen, Table2 } from 'lucide-react'
import { FloatingWindow } from '../ui/floating-window'
import { StoreBrowser } from './StoreBrowser'
import { DataStores } from '../Sidebar'

/**
 * Raw rows, in a window.
 *
 * This was briefly a route that replaced the whole pane. A window is the better
 * fit in practice: reading rows is something you do *while* looking at
 * something else — a chat, a trace — and a full-screen takeover makes you leave
 * the thing you were checking against. Peek exists for exactly that, and a
 * route cannot offer it.
 */
export function StoreWindow({
  open,
  store,
  table,
  onClose,
  onOpenStore,
}: {
  open: boolean
  store: string | null
  table: string | null
  onClose: () => void
  onOpenStore: (store: string, table: string) => void
}) {
  const [treeOpen, setTreeOpen] = useState(true)
  return (
    <FloatingWindow
      id="stores"
      open={open}
      onClose={onClose}
      title="Raw store contents"
      subtitle={store && table ? `${store} / ${table}` : undefined}
      icon={<Table2 size={16} className="theme-accent" />}
      width={1152}
      height={750}
    >
      {({ minimized }) => (<>
      {/* The same tree as the sidebar, with room to breathe: a sidebar with
          every store expanded is too cramped to browse in. */}
      <div className="flex flex-1 min-h-0">
        {/* Width animates; the tree keeps its full width inside and fades, so
            its rows slide out of view instead of rewrapping mid-animation. */}
        <div
          className={`relative shrink-0 min-h-0 overflow-hidden border-r theme-border transition-[width] duration-300 ease-in-out motion-reduce:transition-none ${
            treeOpen ? 'w-60' : 'w-9'
          }`}
        >
          <div
            inert={!treeOpen}
            className={`w-60 h-full flex flex-col min-h-0 p-3 transition-opacity duration-200 motion-reduce:transition-none ${
              treeOpen ? 'opacity-100' : 'opacity-0'
            }`}
          >
            <button
              type="button"
              onClick={() => setTreeOpen(false)}
              aria-label="Hide data stores"
              title="Hide data stores"
              className="absolute top-2.5 right-2 z-10 p-1 rounded theme-text-muted hover:theme-text hover:bg-[color-mix(in_srgb,var(--text-main)_9%,transparent)] transition-colors"
            >
              <PanelLeftClose size={13} />
            </button>
            <DataStores onOpenStore={onOpenStore} activeStore={{ store, table }} />
          </div>
          <button
            type="button"
            inert={treeOpen}
            onClick={() => setTreeOpen(true)}
            aria-label="Show data stores"
            title="Show data stores"
            className={`absolute top-1.5 left-1.5 p-1 rounded theme-text-muted hover:theme-text hover:bg-[color-mix(in_srgb,var(--text-main)_9%,transparent)] transition-[opacity,color,background-color] duration-200 ${
              treeOpen ? 'opacity-0' : 'opacity-100'
            }`}
          >
            <PanelLeftOpen size={13} />
          </button>
        </div>
        <div className="flex-1 min-w-0 min-h-0 flex flex-col">
          {store && table ? (
            <StoreBrowser key={`${store}/${table}`} store={store} table={table} minimized={minimized} />
          ) : (
            <div className="flex-1 flex items-center justify-center text-sm theme-text-muted">
              Pick a table on the left to see its rows.
            </div>
          )}
        </div>
      </div>
      </>)}
    </FloatingWindow>
  )
}
