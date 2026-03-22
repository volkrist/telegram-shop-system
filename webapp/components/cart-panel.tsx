"use client";

import type { CartResponse } from "@/lib/types";

type Props = {
  cart: CartResponse | null;
  onIncrease: (productId: number, nextQty: number) => void;
  onDecrease: (productId: number, nextQty: number) => void;
  onRemove: (productId: number) => void;
  onClear: () => void;
};

export function CartPanel({
  cart,
  onIncrease,
  onDecrease,
  onRemove,
  onClear,
}: Props) {
  const items = cart?.items ?? [];

  return (
    <div className="rounded-2xl border border-neutral-200 bg-white p-4">
      <div className="mb-4 flex items-center justify-between">
        <h2 className="text-lg font-semibold">Корзина</h2>
        {items.length > 0 ? (
          <button
            type="button"
            onClick={onClear}
            className="text-sm text-red-600"
          >
            Очистить
          </button>
        ) : null}
      </div>

      {items.length === 0 ? (
        <p className="text-sm text-neutral-500">Корзина пустая</p>
      ) : (
        <>
          <div className="space-y-3">
            {items.map((item) => (
              <div
                key={item.id}
                className="rounded-xl border border-neutral-100 p-3"
              >
                <div className="mb-2 flex items-start justify-between gap-3">
                  <div>
                    <div className="font-medium">{item.product.name}</div>
                    <div className="text-sm text-neutral-500">
                      {item.product.price}
                    </div>
                  </div>

                  <button
                    type="button"
                    onClick={() => onRemove(item.product.id)}
                    className="text-sm text-red-600"
                  >
                    Удалить
                  </button>
                </div>

                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() =>
                        onDecrease(item.product.id, item.quantity - 1)
                      }
                      className="rounded-lg border border-neutral-200 px-3 py-1"
                    >
                      -
                    </button>

                    <span className="min-w-6 text-center">{item.quantity}</span>

                    <button
                      type="button"
                      onClick={() =>
                        onIncrease(item.product.id, item.quantity + 1)
                      }
                      className="rounded-lg border border-neutral-200 px-3 py-1"
                    >
                      +
                    </button>
                  </div>

                  <div className="text-sm font-medium">{item.subtotal}</div>
                </div>
              </div>
            ))}
          </div>

          <div className="mt-4 border-t border-neutral-100 pt-4 text-base font-semibold">
            Итого: {cart?.total ?? "0"}
          </div>
        </>
      )}
    </div>
  );
}
