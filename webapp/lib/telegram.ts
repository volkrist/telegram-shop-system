declare global {
  interface Window {
    Telegram?: {
      WebApp?: TelegramWebApp;
    };
  }
}

export type TelegramWebApp = {
  initDataUnsafe?: {
    user?: {
      id?: number;
      first_name?: string;
      last_name?: string;
      username?: string;
      phone_number?: string;
    };
  };
  ready: () => void;
  expand: () => void;
  close?: () => void;
  MainButton?: {
    text: string;
    color?: string;
    textColor?: string;
    isVisible: boolean;
    isActive: boolean;
    setText: (text: string) => void;
    show: () => void;
    hide: () => void;
    enable: () => void;
    disable: () => void;
    onClick: (cb: () => void) => void;
    offClick: (cb: () => void) => void;
  };
  BackButton?: {
    show: () => void;
    hide: () => void;
    onClick: (cb: () => void) => void;
    offClick: (cb: () => void) => void;
  };
};

export function getTelegramWebApp(): TelegramWebApp | null {
  if (typeof window === "undefined") return null;
  return window.Telegram?.WebApp ?? null;
}

export function initTelegramWebApp() {
  const tg = getTelegramWebApp();
  if (!tg) return null;

  tg.ready();
  tg.expand();

  return tg;
}

export function getTelegramUserId(): number | null {
  const tg = getTelegramWebApp();
  return tg?.initDataUnsafe?.user?.id ?? null;
}

const DEMO_TG_STORAGE_KEY = "telegram_shop_demo_tg_id";

/**
 * Stable synthetic Telegram id when the shop is opened in a normal browser
 * (not inside Telegram WebApp). Cart/checkout then use the same id for this tab session.
 */
export function getOrCreateBrowserDemoTelegramId(): number {
  if (typeof window === "undefined") {
    return 9_000_000_000_001;
  }
  try {
    const existing = sessionStorage.getItem(DEMO_TG_STORAGE_KEY);
    if (existing) {
      const n = Number(existing);
      if (Number.isFinite(n) && n > 0) return n;
    }
    const n =
      9_000_000_000_000 + Math.floor(Math.random() * 999_999_999);
    sessionStorage.setItem(DEMO_TG_STORAGE_KEY, String(n));
    return n;
  } catch {
    return 9_000_000_000_001;
  }
}

export function getTelegramUserName(): string {
  const tg = getTelegramWebApp();
  const user = tg?.initDataUnsafe?.user;

  if (!user) return "";

  const firstName = user.first_name?.trim() ?? "";
  const lastName = user.last_name?.trim() ?? "";

  return `${firstName} ${lastName}`.trim();
}
