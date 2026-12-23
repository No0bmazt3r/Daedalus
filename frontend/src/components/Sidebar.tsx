import { useEffect, useRef, useState } from 'react'
import { LabyrinthIcon } from "./LabyrinthIcon";
import { Button } from './ui/button'
import { ScrollArea } from './ui/scroll-area'
import { Collapse } from './ui/collapse'
import { Plus, PanelLeftClose, Search, Circle, Settings, Network, Hammer, Map as MapIcon, Palette, MoreHorizontal, Pencil, Trash2, Sparkles, Ghost, Database, HardDrive, ChevronRight, Table2, Activity, Monitor, SquareArrowOutUpRight } from 'lucide-react'
import { useNavigate } from '@tanstack/react-router'
import { Skeleton } from './ui/skeleton'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "./ui/dropdown-menu"
import { useSessions } from '../contexts/SessionsContext'
import { useSettings } from '../contexts/SettingsContext'
import { useUiPrefs } from '../contexts/UiPrefsContext'
import { sessionLabel, type ChatSession } from '../lib/sessionsClient'
import { logCatalogue, type LogStore } from '../lib/systemClient'
import { useConfirm } from './ui/confirm-dialog'

interface SidebarProps {
  onClose: () => void;
  onOpenTheme: () => void;
  onOpenSettings: () => void;
  onOpenForge: () => void;
  onOpenBlueprints: () => void;
  onOpenThread: () => void;
  /** Opens the raw-row window on one table. */
  onOpenStore: (store: string, table: string) => void;
  /** Opens that window on the whole tree, for when the sidebar is too cramped. */
  onPopOutStores: () => void;
  /** The table currently open in that window, so the row can be highlighted. */
  activeStore?: { store: string | null; table: string | null } | null;
}

/** One chat row: click to open, hover for rename/delete, double-click to rename. */
/**
 * Each chat with the forks made from it (edit, retry, rerun, fork), newest
 * activity first. A fork of a fork files under the same original; one whose
 * original is gone or off this page stands on its own.
 */
function groupForks(sessions: ChatSession[]): { session: ChatSession; forks: ChatSession[] }[] {
  const byId = new Map(sessions.map((s) => [s.session_id, s]))
  const rootOf = (s: ChatSession): string => {
    const seen = new Set<string>()
    let cur = s
    while (cur.forked_from && byId.has(cur.forked_from) && !seen.has(cur.session_id)) {
      seen.add(cur.session_id)
      cur = byId.get(cur.forked_from)!
    }
    return cur.session_id
  }
  const groups = new Map<string, ChatSession[]>()
  for (const s of sessions) {
    const root = rootOf(s)
    groups.set(root, [...(groups.get(root) ?? []), s])
  }
  return [...groups].map(([root, members]) => ({
    session: byId.get(root)!,
    forks: members.filter((m) => m.session_id !== root),
  }))
}

function SessionRow({
  session,
  active,
  onSelect,
  onRename,
  onRetitle,
  onDelete,
  titling = false,
}: {
  session: ChatSession
  active: boolean
  /** The title is still being written: show a loading bar, not the first message. */
  titling?: boolean
  onSelect: () => void
  onRename: (title: string) => void
  /** Ask the background title job to name it from the conversation. */
  onRetitle: () => void
  onDelete: () => void
}) {
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState(sessionLabel(session))
  const inputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    if (editing) inputRef.current?.select()
  }, [editing])

  const commit = () => {
    setEditing(false)
    const clean = draft.trim()
    if (clean && clean !== sessionLabel(session)) onRename(clean)
    else setDraft(sessionLabel(session))
  }

  if (editing) {
    return (
      <input
        aria-label="Chat title"
        ref={inputRef}
        value={draft}
        onChange={(e) => setDraft(e.target.value)}
        onBlur={commit}
        onKeyDown={(e) => {
          if (e.key === 'Enter') commit()
          if (e.key === 'Escape') { setDraft(sessionLabel(session)); setEditing(false) }
        }}
        className="w-full h-8 px-2 text-sm rounded-md theme-card border theme-border theme-text outline-none focus:ring-1 focus:ring-[color-mix(in_srgb,var(--primary)_55%,transparent)]"
      />
    )
  }

  return (
    <div className={`group/row flex items-center rounded-md ${active ? 'theme-track' : 'hover:bg-[color-mix(in_srgb,var(--text-main)_9%,transparent)]'}`}>
      <Button
        variant="ghost"
        onClick={onSelect}
        onDoubleClick={() => setEditing(true)}
        title={session.origin === 'mainui' ? `${sessionLabel(session)} (started in MainUI)` : sessionLabel(session)}
        className={`flex-1 min-w-0 justify-start h-8 px-2 text-sm font-normal hover:bg-transparent ${active ? 'theme-text' : 'theme-text-muted hover:theme-text'}`}
      >
        {/* A chat opened from CO2SorptionDT's MainUI is marked; each turn's own origin is in the Thread. */}
        {session.origin === 'mainui' ? (
          <Monitor size={11} className="shrink-0 mr-1.5 status-info" aria-label="Started in MainUI" />
        ) : (
          <Circle size={8} className={`shrink-0 mr-2 ${active ? 'theme-accent opacity-100' : 'opacity-60'}`} />
        )}
        {titling ? (
          <span className="flex-1 py-1" role="status" aria-label="Writing a title for this chat">
            <Skeleton className="h-3 w-3/4" />
          </span>
        ) : (
          <span className="truncate">{sessionLabel(session)}</span>
        )}
      </Button>
      <DropdownMenu>
        <DropdownMenuTrigger
          aria-label={`Options for ${sessionLabel(session)}`}
          className="shrink-0 w-7 h-8 flex items-center justify-center rounded-md theme-text-muted opacity-0 group-hover/row:opacity-100 data-[state=open]:opacity-100 hover:theme-text outline-none"
        >
          <MoreHorizontal size={14} />
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end" className="w-40 theme-card theme-border theme-text border p-1">
          <DropdownMenuItem onClick={() => setEditing(true)} className="py-2 px-2 cursor-pointer hover:bg-[color-mix(in_srgb,var(--text-main)_9%,transparent)] rounded-md text-sm">
            <Pencil size={14} className="mr-2 theme-text-muted" /> Rename
          </DropdownMenuItem>
          <DropdownMenuItem
            onClick={onRetitle}
            title="Name this chat based on what it's about. A model writes it in the background"
            className="py-2 px-2 cursor-pointer hover:bg-[color-mix(in_srgb,var(--text-main)_9%,transparent)] rounded-md text-sm"
          >
            <Sparkles size={14} className="mr-2 theme-text-muted" /> Auto-name
          </DropdownMenuItem>
          <DropdownMenuItem onClick={onDelete} className="py-2 px-2 cursor-pointer hover:bg-[color-mix(in_srgb,var(--text-main)_9%,transparent)] rounded-md text-sm status-bad">
            <Trash2 size={14} className="mr-2" /> Delete
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
    </div>
  )
}

/**
 * The five stores, browsable from the sidebar.
 *
 * This lives next to the chat history rather than inside Settings → System (Storage health)
 * on purpose. Settings answers "is everything healthy"; that is a question you
 * ask occasionally. "What is actually in this table right now" is a question
 * you ask constantly while building, so it belongs one click away, in the same
 * list you already navigate with.
 */
export function DataStores({
  onOpenStore,
  activeStore,
  onPopOut,
}: {
  onOpenStore: (store: string, table: string) => void
  activeStore?: { store: string | null; table: string | null } | null
  /** Sidebar only: the window's own copy has nowhere further to go. */
  onPopOut?: () => void
}) {
  const [stores, setStores] = useState<LogStore[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [open, setOpen] = useState<Record<string, boolean>>({})

  useEffect(() => {
    let cancelled = false

    const load = async () => {
      try {
        const loaded = await logCatalogue()
        if (cancelled) return
        setStores((prev) => {
          // Open a store with rows automatically, but only on the first load.
          if (prev === null) {
            const withRows = loaded.find(
              (s) => s.available && s.tables.some((t) => (t.rows ?? 0) > 0),
            )
            const first = withRows ?? loaded.find((s) => s.available && s.tables.length)
            if (first) setOpen({ [first.store]: true })
          }
          return loaded
        })
      } catch (e) {
        if (!cancelled) setError(e instanceof Error ? e.message : 'unavailable')
      }
    }

    void load()
    // Not while the tab is hidden: nobody is reading the counts.
    const timer = setInterval(() => { if (!document.hidden) void load() }, 3000)

    return () => {
      cancelled = true
      clearInterval(timer)
    }
  }, [])

  return (
    // Its own scroll region, sized by the sidebar. The heading stays put so an
    // expanded store scrolls *under* its own label rather than pushing it away.
    <div className="flex flex-col min-h-0 flex-1">
      <div className="flex items-center justify-between px-2 mb-1 shrink-0">
        <span className="text-[11px] font-medium theme-text-muted">Data stores</span>
        {onPopOut && (
          <button
            type="button"
            onClick={onPopOut}
            aria-label="Open data stores in a window"
            title="Open in a window"
            className="p-1 -mr-1 rounded theme-text-muted hover:theme-text hover:bg-[color-mix(in_srgb,var(--text-main)_9%,transparent)] transition-colors"
          >
            <SquareArrowOutUpRight size={12} />
          </button>
        )}
      </div>

      {error && (
        <span className="px-2 py-1 text-xs status-warn block">
          Can't reach the backend, so stores can't be listed
        </span>
      )}
      {!stores && !error && (
        <div className="px-2 py-1 space-y-1.5" role="status" aria-busy="true" aria-live="polite">
          <span className="sr-only">Loading data stores</span>
          {Array.from({ length: 5 }).map((_, i) => (
            <Skeleton key={i} className="h-4 w-full" />
          ))}
        </div>
      )}

      <ScrollArea className="flex-1 min-h-0" hideScrollbar>
      <div className="flex flex-col gap-0.5">
        {stores?.map((store) => {
          const isOpen = !!open[store.store]
          return (
            <div key={store.store}>
              <button
                onClick={() => setOpen((o) => ({ ...o, [store.store]: !o[store.store] }))}
                className="w-full flex items-center h-8 px-2 rounded-md text-sm font-normal theme-text-muted hover:theme-text hover:bg-[color-mix(in_srgb,var(--text-main)_9%,transparent)] transition-colors"
              >
                <ChevronRight
                  size={13}
                  className={`shrink-0 mr-1 transition-transform ${isOpen ? 'rotate-90' : ''}`}
                />
                {store.store === 'sensor' ? (
                  <HardDrive size={14} className="mr-2 shrink-0 theme-accent" />
                ) : (
                  <Database size={14} className="mr-2 shrink-0 theme-accent" />
                )}
                <span className="truncate flex-1 text-left">{store.label}</span>
                {/* Health is Settings' job; the dot here is only so a store
                    that cannot be read does not look like an empty one. */}
                {!store.available && (
                  <span className="shrink-0 w-1.5 h-1.5 rounded-full status-bad-fill" title={store.error || 'unavailable'} />
                )}
              </button>

              <Collapse
                open={isOpen}
                className="flex flex-col gap-0.5 ml-[22px] mt-0.5 mb-1 pl-2 border-l theme-border"
              >
                  {store.available && store.tables.length === 0 && (
                    <span className="px-2 py-1 text-xs theme-text-muted">No tables</span>
                  )}
                  {!store.available && (
                    <span className="px-2 py-1 text-xs theme-text-muted">
                      {store.error || 'Unavailable'}
                    </span>
                  )}
                  {store.tables.map((table) => {
                    const active =
                      activeStore?.store === store.store && activeStore?.table === table.name
                    return (
                      <button
                        key={table.name}
                        onClick={() => onOpenStore(store.store, table.name)}
                        className={`w-full flex items-center h-7 px-2 rounded-md text-xs transition-colors ${
                          active
                            ? 'theme-track theme-text'
                            : 'theme-text-muted hover:theme-text hover:bg-[color-mix(in_srgb,var(--text-main)_9%,transparent)]'
                        }`}
                      >
                        <Table2 size={11} className="shrink-0 mr-2 opacity-60" />
                        <span className="truncate flex-1 text-left font-mono">{table.name}</span>
                        <span className="shrink-0 ml-2 tabular-nums opacity-60">
                          {table.rows ?? '-'}
                        </span>
                      </button>
                    )
                  })}
              </Collapse>
            </div>
          )
        })}
      </div>
      </ScrollArea>
    </div>
  )
}

export function Sidebar({ onClose, onOpenTheme, onOpenSettings, onOpenForge, onOpenBlueprints, onOpenThread, onOpenStore, onPopOutStores, activeStore }: SidebarProps) {
  const { sessions, activeSessionId, status, sending, newChat, selectSession, rename, retitle, remove } = useSessions()
  const [confirm, confirmDialog] = useConfirm()
  const { isIncognito } = useSettings()
  const navigate = useNavigate()
  const { show, profile } = useUiPrefs()
  // The onboarding answer; a fresh install that skipped it shows a neutral label.
  const userName = profile?.name || 'You'
  const [filter, setFilter] = useState('')
  const [searching, setSearching] = useState(false)

  // No shortcut opens this any more — `Ctrl+K` is the command palette, which
  // reaches more than this list and works with the sidebar hidden. The filter
  // kept the magnifier, because narrowing a list you are already reading is
  // the one thing it was better at than an overlay covering that list.

  const needle = filter.trim().toLowerCase()
  const visible = needle
    ? sessions.filter((s) => sessionLabel(s).toLowerCase().includes(needle))
    : sessions
  // Forks are filed under the chat they came from; a search lists flat.
  const [openForks, setOpenForks] = useState<Set<string>>(() => new Set())
  const rows = needle ? visible.map((s) => ({ session: s, forks: [] })) : groupForks(visible)

  return (
    <div className="flex flex-col h-full theme-sidebar zone-sidebar theme-text font-sans border-r theme-border transition-colors duration-200">
      {confirmDialog}
      {/* Header. The close button stays even when the brand is hidden — losing
          the way to collapse the column is a different thing from tidying it. */}
      <div className="flex items-center justify-between p-3">
        {show('sidebar-brand') ? (
        <div className="flex items-center gap-2 px-2 cursor-pointer hover:bg-[color-mix(in_srgb,var(--text-main)_9%,transparent)] p-1.5 rounded-md transition-colors">
          <LabyrinthIcon className="w-5 h-5 zone-brand" />
          <span className="font-semibold text-[15px] tracking-wide font-serif zone-brand-text">Daedalus</span>
        </div>
        ) : <span />}
        <div className="flex items-center gap-1">
          {onClose && (
            <Button variant="ghost" size="icon" onClick={onClose} aria-label="Close sidebar" title="Close sidebar" className="w-8 h-8 theme-text-muted hover:theme-text hover:bg-[color-mix(in_srgb,var(--text-main)_9%,transparent)]">
              <PanelLeftClose size={16} />
            </Button>
          )}
        </div>
      </div>

      {/* New Chat Button */}
      {show('sidebar-new') && (
      <div className="px-3 mb-4">
        <Button
          onClick={newChat}
          className="w-full justify-start gap-2 theme-surface-strong hover:bg-[color-mix(in_srgb,var(--text-main)_14%,transparent)] theme-text theme-border shadow-none font-normal h-9"
        >
          <Plus size={16} />
          New
        </Button>
      </div>
      )}

      {/* The three core modules never scroll — three rows that are always there.
          Scrolling is for the two lists below, and each does its own. */}
      {show('sidebar-modules') && (
      <div className="px-3 shrink-0">
        <div className="flex flex-col gap-0.5 mb-4">
          {/* The three core modules — designed in docs/MODULES.md. */}
          {[
            { title: "Ariadne's Thread", icon: Network, onClick: onOpenThread },
            { title: 'The Forge', icon: Hammer, onClick: onOpenForge },
            { title: 'Labyrinth Blueprints', icon: MapIcon, onClick: onOpenBlueprints },
            { title: 'Observability', icon: Activity, onClick: () => void navigate({ to: '/observability' }) },
          ].map((item) => (
            <Button
              key={item.title}
              variant="ghost"
              onClick={item.onClick}
              className="w-full justify-start h-8 px-2 text-sm font-normal theme-text-muted hover:theme-text hover:bg-[color-mix(in_srgb,var(--text-main)_9%,transparent)]"
            >
              <item.icon size={15} className="mr-2 shrink-0 theme-accent" />
              <span className="truncate flex-1 text-left">{item.title}</span>
            </Button>
          ))}
        </div>
      </div>
      )}

      {/* Two lists, two scroll regions, one shared column of space.
          `min-h-0` on every flex parent down to each viewport is what makes them
          scroll rather than grow: a flex item's min-height is `auto`, so `flex-1`
          alone is only a *preferred* height and tall content overrides it — which
          is how expanding a data store used to push the account row off-screen,
          where the shell's `overflow-hidden` clipped it.

          The stores take a fixed 45% of the column and the chats take the rest.
          Sizing the stores to their content instead would move the rule between
          the two lists every time a store is expanded or a table appears, so the
          chat list would jump under the cursor. The cut is where it always is;
          an expanded store scrolls inside it. */}
      <div className="flex-1 min-h-0 flex flex-col px-3 gap-3">
        {/* Chats and tasks */}
        {show('sidebar-chats') && (
        <div className="flex-1 min-h-0 flex flex-col">
          <div
            className="flex items-center justify-between px-2 mb-1 group cursor-pointer shrink-0"
            onClick={() => setSearching((v) => !v)}
          >
            <span className="text-[11px] font-medium theme-text-muted">Chats and tasks</span>
            <Search size={12} className={`theme-text-muted transition-opacity ${searching ? '' : 'opacity-0 group-hover:opacity-100'}`} />
          </div>

          {searching && (
            <input
              aria-label="Search chats"
              autoFocus
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
              onKeyDown={(e) => { if (e.key === 'Escape') { setFilter(''); setSearching(false) } }}
              placeholder="Filter chats…"
              className="w-full h-8 px-2 mb-1 text-sm rounded-md theme-card border theme-border theme-text outline-none focus:ring-1 focus:ring-[color-mix(in_srgb,var(--primary)_55%,transparent)] placeholder:opacity-50 shrink-0"
            />
          )}

          <ScrollArea className="flex-1 min-h-0" hideScrollbar>
          <div className="flex flex-col gap-0.5">
            {/* Incognito chats are deliberately absent from this list — that is
                what makes them incognito — so the current one is shown here as
                a marker rather than as a row that would outlive the session. */}
            {isIncognito && (
              <div className="flex items-center h-8 px-2 text-sm incognito-text opacity-80">
                <Ghost size={13} className="shrink-0 mr-2" />
                <span className="truncate">Off the record, not saved</span>
              </div>
            )}

            {status === 'loading' && sessions.length === 0 && (
              <div className="px-2 py-1 space-y-1.5" role="status" aria-busy="true" aria-live="polite">
                <span className="sr-only">Loading chats</span>
                {/* Varying widths, because a stack of identical bars reads as a
                    table rather than a list of differently-titled chats. */}
                {['w-4/5', 'w-full', 'w-3/5', 'w-11/12', 'w-2/3'].map((w, i) => (
                  <Skeleton key={i} className={`h-4 ${w}`} />
                ))}
              </div>
            )}

            {status === 'offline' && (
              <span className="px-2 py-1 text-xs status-warn">
                Can't reach the backend, so chats can't be listed
              </span>
            )}

            {status === 'ready' && visible.length === 0 && !isIncognito && (
              <span className="px-2 py-1 text-xs theme-text-muted">
                {needle ? 'No chats match that.' : 'No chats yet. Ask something to start one.'}
              </span>
            )}

            {rows.map(({ session: root, forks }) => {
              const holdsActive = forks.some((f) => f.session_id === activeSessionId)
              const open = openForks.has(root.session_id) || holdsActive
              const toggle = () => setOpenForks((prev) => {
                const next = new Set(prev)
                if (next.has(root.session_id)) next.delete(root.session_id)
                else next.add(root.session_id)
                return next
              })
              return (
              <div key={root.session_id}>
              {[root, ...(open ? forks : [])].map((session) => (
              <div key={session.session_id} className={session === root ? '' : 'ml-3 pl-2 border-l theme-border'}>
              <SessionRow
                key={session.session_id}
                session={session}
                active={session.session_id === activeSessionId}
                onSelect={() => selectSession(session.session_id)}
                onRename={(title) => void rename(session.session_id, title)}
                onRetitle={() => void retitle(session.session_id)}
                // Until a model has named it: while its first answer is being
                // written, then while the title job runs. A chat the model or
                // the operator already named never shows this.
                titling={
                  !!session.title_pending ||
                  (sending && session.session_id === activeSessionId &&
                    session.title_source !== 'model' && session.title_source !== 'user')
                }
                onDelete={async () => {
                  const ok = await confirm({
                    title: `Delete "${sessionLabel(session)}"?`,
                    body: 'The chat and all its messages are deleted for good.',
                    confirmLabel: 'Delete chat',
                    danger: true,
                  })
                  if (ok) void remove(session.session_id)
                }}
              />
              </div>
              ))}
              {forks.length > 0 && !holdsActive && (
                <button
                  type="button"
                  onClick={toggle}
                  aria-expanded={open}
                  className="ml-3 flex items-center gap-1 h-6 px-2 text-xs rounded theme-text-muted hover:theme-text"
                >
                  <ChevronRight size={11} className={`transition-transform ${open ? 'rotate-90' : ''}`} />
                  {open ? 'Hide' : 'Show'} {forks.length} fork{forks.length === 1 ? '' : 's'}
                </button>
              )}
              </div>
              )
            })}
          </div>
          </ScrollArea>
        </div>
        )}

        {/* Separated by a rule, because two lists that scroll independently need
            to look like two things rather than one list with a gap in it. The
            rule and the cap are dropped when the chat list is hidden: one list
            in a column needs neither a separator nor a share of the space. */}
        {show('sidebar-stores') && (
        <div
          className={`min-h-0 flex flex-col ${
            show('sidebar-chats')
              ? 'basis-[45%] grow-0 border-t theme-border pt-3 pb-1'
              : 'flex-1 pb-1'
          }`}
        >
          <DataStores onOpenStore={onOpenStore} activeStore={activeStore} onPopOut={onPopOutStores} />
        </div>
        )}
      </div>

      {/* Bottom Section */}
      {show('sidebar-account') && (
      <div className="p-3 border-t theme-border mt-auto flex flex-col gap-1">
        <DropdownMenu>
          <DropdownMenuTrigger className="flex items-center justify-between p-2 rounded-md hover:bg-[color-mix(in_srgb,var(--text-main)_9%,transparent)] cursor-pointer transition-colors w-full border-none outline-none">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-full theme-bg-primary zone-toggle-active flex items-center justify-center font-bold theme-text-on-primary text-xs">{userName[0].toUpperCase()}</div>
              <span className="text-sm font-medium">{userName}</span>
            </div>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-64 theme-card theme-border theme-text p-2">
            <div className="flex flex-col px-2 py-2 mb-1">
              <span className="font-semibold text-base">{userName}</span>
            </div>
            <DropdownMenuSeparator className="theme-border my-1 border-b" />
            <DropdownMenuItem onClick={onOpenTheme} className="py-2.5 px-2 cursor-pointer hover:bg-[color-mix(in_srgb,var(--text-main)_9%,transparent)] rounded-md">
              <Palette size={16} className="mr-3 theme-text-muted" /> <span className="font-medium text-sm">Theme & Appearance</span>
            </DropdownMenuItem>
            <DropdownMenuItem onClick={onOpenSettings} className="py-2.5 px-2 cursor-pointer hover:bg-[color-mix(in_srgb,var(--text-main)_9%,transparent)] rounded-md">
              <Settings size={16} className="mr-3 theme-text-muted" /> <span className="font-medium text-sm">Settings</span>
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
      )}
    </div>
  )
}
