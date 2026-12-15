import { THEME_CHANGE_EVENT, type ThemeState } from './themes'

/**
 * The desktop app's launcher (`desktop/launcher.py`, class `Bridge`), reached
 * through pywebview's `window.pywebview.api`. In a browser (`./daedalus.sh dev`
 * or `start`) there is no launcher: `desktop()` resolves to null and every
 * desktop-only feature stays hidden.
 */

export interface UpdateInfo {
  version: string
  current: string
  /** The release page on the public releases repo. */
  page: string
  /** Windows installs it from the app; Linux shows the apt command instead. */
  self_install: boolean
  command: string
}

interface Bridge {
  theme(bg: string, text: string, border: string): Promise<void>
  update_settings(): Promise<{ check: boolean }>
  set_check_updates(on: boolean): Promise<void>
  check_update(): Promise<UpdateInfo | null>
  /** Later: hide this version; a newer one shows again. */
  skip_update(version: string): Promise<void>
  /** '' never arrives: on success the app closes. Otherwise, why it failed. */
  install_update(): Promise<string>
  open_page(url: string): Promise<void>
}

declare global {
  interface Window { pywebview?: { api: Bridge } }
}

let ready: Promise<Bridge | null> | null = null

/** The launcher's API once pywebview has injected it, or null outside the desktop app. */
export function desktop(): Promise<Bridge | null> {
  ready ??= new Promise((resolve) => {
    if (window.pywebview?.api) return resolve(window.pywebview.api)
    // pywebview injects the API shortly after load and fires this event; a
    // browser never does, so give up after a few seconds.
    const done = () => resolve(window.pywebview?.api ?? null)
    window.addEventListener('pywebviewready', done, { once: true })
    setTimeout(done, 4000)
  })
  return ready
}

/**
 * Keep the Windows title bar in the theme's colours (the launcher paints the
 * last-used theme at startup; this follows every change after). Call once.
 */
export function followThemeInTitleBar(): void {
  window.addEventListener(THEME_CHANGE_EVENT, (e) => {
    const { bg, text, border } = (e as CustomEvent<ThemeState>).detail.colors
    void desktop().then((api) => api?.theme(bg, text, border))
  })
}
