"use client";

import type { Category } from "@/lib/types";

type Props = {
  categories: Category[];
  selectedCategoryId: number | null;
  onSelect: (categoryId: number | null) => void;
};

export function CategoryList({
  categories,
  selectedCategoryId,
  onSelect,
}: Props) {
  return (
    <div className="flex gap-2 overflow-x-auto pb-1">
      <button
        type="button"
        onClick={() => onSelect(null)}
        className={`shrink-0 rounded-full border px-4 py-2 text-sm ${
          selectedCategoryId === null
            ? "border-neutral-900 bg-neutral-900 text-white"
            : "border-neutral-200 bg-white text-neutral-900"
        }`}
      >
        Все
      </button>

      {categories.map((category) => (
        <button
          key={category.id}
          type="button"
          onClick={() => onSelect(category.id)}
          className={`shrink-0 whitespace-nowrap rounded-full border px-4 py-2 text-sm ${
            selectedCategoryId === category.id
              ? "border-neutral-900 bg-neutral-900 text-white"
              : "border-neutral-200 bg-white text-neutral-900"
          }`}
        >
          {category.name}
        </button>
      ))}
    </div>
  );
}
