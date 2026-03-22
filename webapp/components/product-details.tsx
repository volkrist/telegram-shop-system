"use client";

import { resolveMediaUrl } from "@/lib/media";
import type { Product } from "@/lib/types";

type Props = {
  product: Product;
  onBack: () => void;
  /** true если товар добавлен */
  onAddToCart: (productId: number) => boolean | Promise<boolean>;
  onGoToCart: () => void;
  cartBusy?: boolean;
};

export function ProductDetails({
  product,
  onBack,
  onAddToCart,
  onGoToCart,
  cartBusy,
}: Props) {
  const imageUrl = resolveMediaUrl(product.image ?? null);

  return (
    <section className="space-y-4">
      <button
        type="button"
        className="text-sm underline"
        style={{ color: "var(--tg-link-color)" }}
        onClick={onBack}
      >
        ← Назад
      </button>

      <div
        className="rounded-2xl border p-4"
        style={{
          background: "var(--tg-secondary-bg-color)",
          borderColor: "var(--tg-hint-color)",
        }}
      >
        {imageUrl ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={imageUrl}
            alt={product.name}
            className="mb-3 w-full rounded-xl object-cover"
            style={{ maxHeight: "min(50vh, 320px)" }}
          />
        ) : null}

        <h2 className="text-xl font-semibold">{product.name}</h2>

        <p
          className="mt-2 whitespace-pre-wrap text-sm"
          style={{ color: "var(--tg-hint-color)" }}
        >
          {product.description}
        </p>

        <div className="mt-3 text-lg font-semibold">{product.price}</div>

        <div className="mt-4 space-y-2">
          <button
            type="button"
            disabled={cartBusy}
            onClick={() => {
              void onAddToCart(product.id);
            }}
            className="w-full rounded-xl px-4 py-3 disabled:opacity-50"
            style={{
              background: "var(--tg-button-color)",
              color: "var(--tg-button-text-color)",
            }}
          >
            В корзину
          </button>

          <button
            type="button"
            disabled={cartBusy}
            onClick={async () => {
              const ok = await Promise.resolve(onAddToCart(product.id));
              if (ok) onGoToCart();
            }}
            className="w-full rounded-xl border px-4 py-3 disabled:opacity-50"
            style={{
              borderColor: "var(--tg-hint-color)",
              color: "var(--tg-text-color)",
            }}
          >
            В корзину и перейти
          </button>
        </div>
      </div>
    </section>
  );
}
