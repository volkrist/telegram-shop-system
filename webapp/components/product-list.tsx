"use client";

import { resolveMediaUrl } from "@/lib/media";
import type { Product } from "@/lib/types";

type Props = {
  products: Product[];
  onAddToCart: (productId: number) => void | Promise<boolean>;
  onSelectProduct?: (product: Product) => void;
  cartBusy?: boolean;
};

export function ProductList({
  products,
  onAddToCart,
  onSelectProduct,
  cartBusy,
}: Props) {
  if (products.length === 0) {
    return (
      <div className="rounded-2xl border border-neutral-200 bg-white p-4 text-sm text-neutral-500">
        Ничего не найдено
      </div>
    );
  }

  return (
    <div className="grid gap-3">
      {products.map((product) => {
        const imageUrl = resolveMediaUrl(product.image ?? null);

        return (
          <div
            key={product.id}
            role={onSelectProduct ? "button" : undefined}
            tabIndex={onSelectProduct ? 0 : undefined}
            className={`flex gap-4 rounded-2xl border border-neutral-200 bg-white p-4 text-left ${onSelectProduct ? "cursor-pointer" : ""}`}
            onClick={
              onSelectProduct
                ? () => {
                    onSelectProduct(product);
                  }
                : undefined
            }
            onKeyDown={
              onSelectProduct
                ? (e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      onSelectProduct(product);
                    }
                  }
                : undefined
            }
          >
            <div className="h-24 w-24 shrink-0 overflow-hidden rounded-xl border border-neutral-100 bg-neutral-100">
              {imageUrl ? (
                // eslint-disable-next-line @next/next/no-img-element
                <img
                  src={imageUrl}
                  alt={product.name}
                  className="h-full w-full object-cover"
                />
              ) : null}
            </div>

            <div className="min-w-0 flex-1">
              <h3 className="text-base font-semibold">{product.name}</h3>
              <p className="mt-1 line-clamp-2 text-sm text-neutral-600">
                {product.description}
              </p>

              <div className="mt-3 flex items-center justify-between gap-3">
                <span className="font-bold">{product.price}</span>

                <button
                  type="button"
                  disabled={cartBusy}
                  onClick={(e) => {
                    e.stopPropagation();
                    onAddToCart(product.id);
                  }}
                  className="rounded-xl bg-neutral-900 px-4 py-2 text-sm text-white disabled:opacity-50"
                >
                  В корзину
                </button>
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
