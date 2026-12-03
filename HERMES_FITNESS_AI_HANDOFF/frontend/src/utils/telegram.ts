// ============================================================================
// frontend/src/utils/telegram.ts — Telegram WebApp SDK Utilities
// ============================================================================
/**
 * Telegram Mini App SDK helpers and utilities.
 */

export interface TelegramWebApp {
  initData: string
  initDataUnsafe: {
    user?: {
      id: number
      first_name: string
      last_name?: string
      username?: string
      language_code?: string
      is_premium?: boolean
    }
    auth_date: number
    hash: string
  }
  version: string
  platform: string
  colorScheme: 'light' | 'dark'
  themeParams: {
    bg_color?: string
    text_color?: string
    hint_color?: string
    link_color?: string
    button_color?: string
    button_text_color?: string
    secondary_bg_color?: string
  }
  isExpanded: boolean
  viewportHeight: number
  viewportStableHeight: number
  headerColor: string
  backgroundColor: string
  BackButton: {
    isVisible: boolean
    onClick: (callback: () => void) => void
    offClick: (callback: () => void) => void
    show: () => void
    hide: () => void
  }
  MainButton: {
    text: string
    color: string
    textColor: string
    isVisible: boolean
    isActive: boolean
    isProgressVisible: boolean
    setText: (text: string) => void
    onClick: (callback: () => void) => void
    offClick: (callback: () => void) => void
    show: () => void
    hide: () => void
    enable: () => void
    disable: () => void
    showProgress: (leaveActive?: boolean) => void
    hideProgress: () => void
    setParams: (params: {
      text?: string
      color?: string
      text_color?: string
      is_active?: boolean
      is_visible?: boolean
    }) => void
  }
  ready: () => void
  expand: () => void
  close: () => void
  enableClosingConfirmation: () => void
  disableClosingConfirmation: () => void
  onEvent: (eventType: string, callback: () => void) => void
  offEvent: (eventType: string, callback: () => void) => void
  sendData: (data: string) => void
  openLink: (url: string, options?: { try_instant_view?: boolean }) => void
  openTelegramLink: (url: string) => void
  openInvoice: (url: string, callback?: (status: string) => void) => void
  showPopup: (params: {
    title?: string
    message: string
    buttons?: Array<{ id?: string; type?: string; text?: string }>
  }, callback?: (button_id: string) => void) => void
  showAlert: (message: string, callback?: () => void) => void
  showConfirm: (message: string, callback?: (confirmed: boolean) => void) => void
  showScanQrPopup: (params: { text?: string }, callback?: (data: string) => void) => string
  closeScanQrPopup: () => void
  readTextFromClipboard: (callback?: (text: string) => void) => void
  requestWriteAccess: (callback?: (granted: boolean) => void) => void
  requestContact: (callback?: (granted: boolean, contact?: any) => void) => void
  invokeCustomMethod: (method: string, params?: any, callback?: (err: any, result: any) => void) => void
}

declare global {
  interface Window {
    Telegram?: {
      WebApp: TelegramWebApp
    }
  }
}

/**
 * Check if running inside Telegram Mini App.
 */
export function isTelegramWebApp(): boolean {
  return typeof window !== 'undefined' && !!window.Telegram?.WebApp
}

/**
 * Get Telegram WebApp instance.
 */
export function getTelegramWebApp(): TelegramWebApp | null {
  return window.Telegram?.WebApp || null
}

/**
 * Initialize Telegram WebApp.
 */
export function initTelegramWebApp(): TelegramWebApp | null {
  const webApp = getTelegramWebApp()
  if (webApp) {
    webApp.ready()
    webApp.expand()
  }
  return webApp
}

/**
 * Get current theme from Telegram.
 */
export function getTelegramTheme(): 'light' | 'dark' {
  const webApp = getTelegramWebApp()
  return webApp?.colorScheme || 'light'
}

/**
 * Get theme colors from Telegram.
 */
export function getTelegramThemeParams() {
  const webApp = getTelegramWebApp()
  return webApp?.themeParams || {}
}

/**
 * Apply Telegram theme to document.
 */
export function applyTelegramTheme() {
  const webApp = getTelegramWebApp()
  if (!webApp) return

  const root = document.documentElement
  const params = webApp.themeParams

  if (params.bg_color) {
    root.style.setProperty('--tg-theme-bg-color', params.bg_color)
  }
  if (params.text_color) {
    root.style.setProperty('--tg-theme-text-color', params.text_color)
  }
  if (params.hint_color) {
    root.style.setProperty('--tg-theme-hint-color', params.hint_color)
  }
  if (params.link_color) {
    root.style.setProperty('--tg-theme-link-color', params.link_color)
  }
  if (params.button_color) {
    root.style.setProperty('--tg-theme-button-color', params.button_color)
  }
  if (params.button_text_color) {
    root.style.setProperty('--tg-theme-button-text-color', params.button_text_color)
  }
  if (params.secondary_bg_color) {
    root.style.setProperty('--tg-theme-secondary-bg-color', params.secondary_bg_color)
  }

  // Apply color scheme class
  root.classList.remove('light', 'dark')
  root.classList.add(webApp.colorScheme)
}

/**
 * Get user data from Telegram WebApp.
 */
export function getTelegramUser() {
  const webApp = getTelegramWebApp()
  return webApp?.initDataUnsafe?.user || null
}

/**
 * Get initData for backend authentication.
 */
export function getTelegramInitData(): string {
  const webApp = getTelegramWebApp()
  return webApp?.initData || ''
}

/**
 * Close Telegram Mini App.
 */
export function closeTelegramWebApp() {
  const webApp = getTelegramWebApp()
  if (webApp) {
    webApp.close()
  }
}

/**
 * Show Telegram alert.
 */
export function showTelegramAlert(message: string): Promise<void> {
  return new Promise((resolve) => {
    const webApp = getTelegramWebApp()
    if (webApp) {
      webApp.showAlert(message, () => resolve())
    } else {
      alert(message)
      resolve()
    }
  })
}

/**
 * Show Telegram confirmation dialog.
 */
export function showTelegramConfirm(message: string): Promise<boolean> {
  return new Promise((resolve) => {
    const webApp = getTelegramWebApp()
    if (webApp) {
      webApp.showConfirm(message, (confirmed) => resolve(confirmed))
    } else {
      resolve(confirm(message))
    }
  })
}
