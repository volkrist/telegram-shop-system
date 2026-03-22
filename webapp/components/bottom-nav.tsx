type BottomNavScreen = "catalog" | "cart" | "orders";

type BottomNavProps = {
  screen: BottomNavScreen;
  cartCount?: number;
  onChange: (screen: BottomNavScreen) => void;
};

type NavItem = {
  key: BottomNavScreen;
  label: string;
};

const ITEMS: NavItem[] = [
  { key: "catalog", label: "Каталог" },
  { key: "cart", label: "Корзина" },
  { key: "orders", label: "Заказы" },
];

export function BottomNav({
  screen,
  cartCount = 0,
  onChange,
}: BottomNavProps) {
  return (
    <nav
      className="sticky bottom-0 z-10 mt-6 grid grid-cols-3 gap-2 rounded-2xl border p-2 shadow-sm"
      style={{ background: "var(--tg-secondary-bg-color)" }}
    >
      {ITEMS.map((item) => {
        const active = screen === item.key;

        return (
          <button
            key={item.key}
            type="button"
            onClick={() => onChange(item.key)}
            className="rounded-xl px-3 py-3 text-sm font-medium"
            style={
              active
                ? {
                    background: "var(--tg-button-color)",
                    color: "var(--tg-button-text-color)",
                  }
                : {
                    background: "transparent",
                    color: "var(--tg-text-color)",
                  }
            }
          >
            <span>{item.label}</span>
            {item.key === "cart" && cartCount > 0 ? (
              <span className="ml-2 rounded-full border px-2 py-0.5 text-xs">
                {cartCount}
              </span>
            ) : null}
          </button>
        );
      })}
    </nav>
  );
}
