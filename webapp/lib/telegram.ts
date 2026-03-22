declare global {
  interface Window {
    Telegram?: {
      WebApp?: TelegramWebApp;
    };
  }
}

export type TelegramThemeParams = {
  bg_color?: string;
  secondary_bg_color?: string;
  text_color?: string;
  hint_color?: string;
  link_color?: string;
  button_color?: string;
  button_text_color?: string;
  destructive_text_color?: string;
  header_bg_color?: string;
  accent_text_color?: string;
  section_bg_color?: string;
  section_header_text_color?: string;
  subtitle_text_color?: string;
};

export type TelegramWebAppUser = {
  id?: number;
  first_name?: string;
  last_name?: string;
  username?: string;
  phone_number?: string;
};

export type TelegramWebApp = {
  initData?: string;
  initDataUnsafe?: {
    user?: TelegramWebAppUser;
    start_param?: string;
  };
  themeParams?: TelegramThemeParams;
  colorScheme?: "light" | "dark";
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

export function getTelegramInitData(): string {
  const tg = getTelegramWebApp();
  return tg?.initData ?? "";
}

export function getTelegramUserId(): number | null {
  const tg = getTelegramWebApp();
  return tg?.initDataUnsafe?.user?.id ?? null;
}

export function getTelegramUserName(): string {
  const tg = getTelegramWebApp();
  const user = tg?.initDataUnsafe?.user;

  if (!user) return "";

  const firstName = user.first_name?.trim() ?? "";
  const lastName = user.last_name?.trim() ?? "";

  return `${firstName} ${lastName}`.trim();
}

export function getTelegramThemeParams(): TelegramThemeParams {
  const tg = getTelegramWebApp();
  return tg?.themeParams ?? {};
}

export function applyTelegramTheme() {
  if (typeof document === "undefined") return;

  const tg = getTelegramWebApp();
  const theme = tg?.themeParams ?? {};

  const root = document.documentElement;

  root.style.setProperty("--tg-bg-color", theme.bg_color ?? "#ffffff");
  root.style.setProperty(
    "--tg-secondary-bg-color",
    theme.secondary_bg_color ?? "#f5f5f5",
  );
  root.style.setProperty("--tg-text-color", theme.text_color ?? "#111111");
  root.style.setProperty("--tg-hint-color", theme.hint_color ?? "#6b7280");
  root.style.setProperty("--tg-link-color", theme.link_color ?? "#2563eb");
  root.style.setProperty("--tg-button-color", theme.button_color ?? "#111111");
  root.style.setProperty(
    "--tg-button-text-color",
    theme.button_text_color ?? "#ffffff",
  );
}

const DEMO_TG_STORAGE_KEY = "telegram_shop_demo_tg_id";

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

    const n = 9_000_000_000_000 + Math.floor(Math.random() * 999_999_999);
    sessionStorage.setItem(DEMO_TG_STORAGE_KEY, String(n));
    return n;
  } catch {
    return 9_000_000_000_001;
  }
}
