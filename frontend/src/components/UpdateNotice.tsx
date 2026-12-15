import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { ArrowUpCircle, Check, Copy, Loader2, X } from 'lucide-react'
import { desktop, type UpdateInfo } from '../lib/desktop'

const EVERY_6_HOURS = 6 * 60 * 60 * 1000

/**
 * "Daedalus x.y.z is available": the desktop app only (no launcher in a browser).
 *
 * Checked at launch and every 6 hours; the launcher returns nothing when the
 * check is off (Settings → General), offline, up to date, or the version was
 * put off with Later. It waits for a decision, so it doesn't time out like a
 * toast, and it sits clear of the error toasts in the bottom corner.
 */
export function UpdateNotice() {
  const [info, setInfo] = useState<UpdateInfo | null>(null)
  const [installing, setInstalling] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [copied, setCopied] = useState(false)

  useEffect(() => {
    let timer = 0
    void desktop().then((api) => {
      if (!api) return
      const check = () => void api.check_update().then((next) => next && setInfo(next))
      check()
      timer = window.setInterval(check, EVERY_6_HOURS)
    })
    return () => window.clearInterval(timer)
  }, [])

  if (!info) return null

  const later = () => {
    void desktop().then((api) => api?.skip_update(info.version))
    setInfo(null)
  }
  const install = async () => {
    setInstalling(true)
    setError(null)
    const why = await (await desktop())?.install_update()
    // On success the app closes before this line; anything here is a failure.
    setInstalling(false)
    setError(why || 'The update could not start.')
  }
  const open = () => void desktop().then((api) => api?.open_page(info.page))
  const copy = async () => {
    await navigator.clipboard.writeText(info.command)
    setCopied(true)
    window.setTimeout(() => setCopied(false), 1500)
  }

  const ring = ' focus:outline-none focus-visible:ring-2 focus-visible:ring-[color-mix(in_srgb,var(--primary)_55%,transparent)]'
  const button = 'rounded-md border theme-border px-2.5 py-1 text-[11px] theme-text transition-colors hover:theme-surface-strong disabled:opacity-50 focus:outline-none focus-visible:ring-2 focus-visible:ring-[color-mix(in_srgb,var(--primary)_55%,transparent)]'
  const primary = 'rounded-md px-2.5 py-1 text-[11px] font-medium text-[var(--primary-contrast)] bg-[var(--primary)] transition-opacity hover:opacity-90 disabled:opacity-60 inline-flex items-center gap-1.5 focus:outline-none focus-visible:ring-2 focus-visible:ring-offset-1 focus-visible:ring-[var(--primary)]'

  return createPortal(
    <div className="pointer-events-none fixed right-4 top-14 z-[205]">
      <section
        role="status"
        aria-label="Update available"
        className="pointer-events-auto w-80 max-w-[calc(100vw-2rem)] rounded-xl border theme-border p-3 shadow-2xl theme-card animate-in fade-in slide-in-from-top-2 duration-200 motion-reduce:animate-none"
      >
        <div className="flex items-start gap-2.5">
          <ArrowUpCircle size={16} className="mt-0.5 shrink-0 theme-accent" aria-hidden />
          <div className="min-w-0 flex-1">
            <p className="text-xs theme-text">Daedalus {info.version} is available</p>
            <p className="mt-0.5 text-[11px] leading-relaxed theme-text-muted">
              {info.self_install
                ? `You have ${info.current}. Updating keeps your chats, data and settings. Daedalus closes, updates and opens again by itself.`
                : `You have ${info.current}. Download the .deb, then install it from the folder you saved it in:`}
            </p>
            {!info.self_install && (
              <div className="mt-1.5 flex items-center gap-1">
                <code translate="no" className="min-w-0 flex-1 truncate rounded theme-surface px-1.5 py-0.5 font-mono text-[10px] theme-text" title={info.command}>
                  {info.command}
                </code>
                <button onClick={() => void copy()} aria-label={copied ? 'Copied' : 'Copy the command'} className={`shrink-0 rounded p-1 theme-text-muted hover:theme-text${ring}`}>
                  {copied ? <Check size={12} aria-hidden /> : <Copy size={12} aria-hidden />}
                </button>
              </div>
            )}
            {error && <p role="alert" className="mt-1 text-[11px] status-bad">{error}</p>}
            <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
              {info.self_install ? (
                <button onClick={() => void install()} disabled={installing} aria-busy={installing} className={primary}>
                  {installing && <Loader2 size={12} className="animate-spin motion-reduce:animate-none" aria-hidden />}
                  {installing ? 'Downloading…' : 'Update now'}
                </button>
              ) : (
                <button onClick={open} className={primary}>Download</button>
              )}
              <button onClick={later} disabled={installing} className={button}>Later</button>
              {info.self_install && (
                <button onClick={open} className={`ml-auto rounded text-[11px] theme-text-muted underline-offset-2 hover:underline hover:theme-text${ring}`}>
                  What&apos;s new
                </button>
              )}
            </div>
          </div>
          <button onClick={later} disabled={installing} aria-label="Dismiss until the next version" className={`shrink-0 rounded p-1 theme-text-muted hover:theme-text disabled:opacity-50${ring}`}>
            <X size={12} aria-hidden />
          </button>
        </div>
      </section>
    </div>,
    document.body,
  )
}
