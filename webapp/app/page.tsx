"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import {
  addToCart,
  clearCart,
  createOrder,
  fetchCart,
  fetchCategories,
  fetchCustomerProfile,
  fetchProducts,
  removeCartItem,
  updateCartItem,
} from "@/lib/api";
import {
  getOrCreateBrowserDemoTelegramId,
  getTelegramUserId,
  getTelegramUserName,
  getTelegramWebApp,
  initTelegramWebApp,
} from "@/lib/telegram";
import type { CartResponse, Category, Product } from "@/lib/types";
import { CartPanel } from "@/components/cart-panel";
import { CategoryList } from "@/components/category-list";
import {
  CheckoutForm,
  type CheckoutFormHandle,
} from "@/components/checkout-form";
import { OrderSuccess } from "@/components/order-success";
import { ProductList } from "@/components/product-list";
import { SearchBar } from "@/components/search-bar";

type Screen = "catalog" | "cart" | "checkout" | "success";

export default function HomePage() {
  const [telegramId, setTelegramId] = useState<number | null>(null);
  const [initialName, setInitialName] = useState("");
  const [initialPhone, setInitialPhone] = useState("");

  const [categories, setCategories] = useState<Category[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [cart, setCart] = useState<CartResponse | null>(null);

  const [selectedCategoryId, setSelectedCategoryId] = useState<number | null>(
    null,
  );
  const [search, setSearch] = useState("");

  const [screen, setScreen] = useState<Screen>("catalog");

  const [loading, setLoading] = useState(true);
  const [cartLoading, setCartLoading] = useState(false);
  const [checkoutLoading, setCheckoutLoading] = useState(false);

  const [error, setError] = useState<string | null>(null);
  const [checkoutError, setCheckoutError] = useState<string | null>(null);

  const [createdOrderId, setCreatedOrderId] = useState<number | null>(null);
  const [browserDemoId, setBrowserDemoId] = useState(false);

  const checkoutFormRef = useRef<CheckoutFormHandle | null>(null);

  useEffect(() => {
    initTelegramWebApp();

    const id = getTelegramUserId();
    const fromQuery =
      typeof window !== "undefined"
        ? new URLSearchParams(window.location.search).get("tg_id")
        : null;

    const envDev = process.env.NEXT_PUBLIC_DEV_TELEGRAM_ID || null;
    const fallbackRaw = fromQuery ?? envDev;
    const fallbackNum =
      fallbackRaw != null && fallbackRaw !== ""
        ? Number(fallbackRaw)
        : null;

    const fromTelegramOrManual =
      id ??
      (fallbackNum != null && Number.isFinite(fallbackNum) ? fallbackNum : null);

    if (fromTelegramOrManual != null) {
      setTelegramId(fromTelegramOrManual);
      setBrowserDemoId(false);
    } else {
      setTelegramId(getOrCreateBrowserDemoTelegramId());
      setBrowserDemoId(true);
    }

    const tgName = getTelegramUserName();
    if (tgName) {
      setInitialName(tgName);
    }
  }, []);

  useEffect(() => {
    async function loadInitial() {
      try {
        setLoading(true);
        setError(null);

        const [categoriesData, productsData] = await Promise.all([
          fetchCategories(),
          fetchProducts(),
        ]);

        setCategories(categoriesData);
        setProducts(productsData);
      } catch (e) {
        setError(e instanceof Error ? e.message : "Ошибка загрузки");
      } finally {
        setLoading(false);
      }
    }

    loadInitial();
  }, []);

  useEffect(() => {
    if (telegramId == null) return;
    const tid = telegramId;

    async function loadCartData() {
      try {
        const data = await fetchCart(tid);
        setCart(data);
      } catch (e) {
        console.error(e);
      }
    }

    loadCartData();
  }, [telegramId]);

  useEffect(() => {
    if (telegramId == null) return;
    const tid = telegramId;

    async function loadCustomerProfile() {
      try {
        const customer = await fetchCustomerProfile(tid);

        if (!customer) return;

        const apiName =
          customer.full_name?.trim() ||
          customer.name?.trim() ||
          [customer.first_name, customer.last_name].filter(Boolean).join(" ").trim() ||
          "";

        const apiPhone =
          customer.phone?.trim() || customer.phone_number?.trim() || "";

        if (apiName) {
          setInitialName(apiName);
        }

        if (apiPhone) {
          setInitialPhone(apiPhone);
        }
      } catch (e) {
        console.error("Failed to load customer profile", e);
      }
    }

    loadCustomerProfile();
  }, [telegramId]);

  useEffect(() => {
    const tg = getTelegramWebApp();
    const backButton = tg?.BackButton;

    if (!backButton) return;

    if (screen === "catalog") {
      backButton.hide();
      return;
    }

    backButton.show();

    const handleBack = () => {
      if (screen === "checkout") {
        setScreen("cart");
      } else if (screen === "cart") {
        setScreen("catalog");
      } else if (screen === "success") {
        setScreen("catalog");
      }
    };

    backButton.onClick(handleBack);

    return () => {
      backButton.offClick(handleBack);
    };
  }, [screen]);

  const visibleCategories = useMemo(() => {
    const root = categories.filter((c) => c.parent_id === null);
    return root.length > 0 ? root : categories;
  }, [categories]);

  const filteredProducts = useMemo(() => {
    const q = search.trim().toLowerCase();

    return products.filter((product) => {
      const matchesCategory =
        selectedCategoryId === null ||
        product.category_id === selectedCategoryId;

      const matchesSearch =
        !q ||
        product.name.toLowerCase().includes(q) ||
        product.description.toLowerCase().includes(q);

      return matchesCategory && matchesSearch;
    });
  }, [products, search, selectedCategoryId]);

  useEffect(() => {
    const tg = getTelegramWebApp();
    const mainButton = tg?.MainButton;

    if (!mainButton) return;

    const hasItems = (cart?.items?.length ?? 0) > 0;

    if (screen !== "checkout" || !hasItems) {
      mainButton.hide();
      return;
    }

    mainButton.setText(
      checkoutLoading
        ? "Оформляем..."
        : `Оформить заказ · ${cart?.total ?? ""}`,
    );

    if (checkoutLoading) {
      mainButton.disable();
    } else {
      mainButton.enable();
    }

    mainButton.show();

    const handleMainButtonClick = () => {
      void checkoutFormRef.current?.submit();
    };

    mainButton.onClick(handleMainButtonClick);

    return () => {
      mainButton.offClick(handleMainButtonClick);
    };
  }, [cart, checkoutLoading, screen]);

  async function reloadCart() {
    if (telegramId == null) return;
    const data = await fetchCart(telegramId);
    setCart(data);
  }

  async function handleAddToCart(productId: number) {
    if (telegramId == null) {
      alert("Telegram ID не найден");
      return;
    }

    try {
      setCartLoading(true);
      const nextCart = await addToCart(telegramId, productId, 1);
      setCart(nextCart);
    } catch (e) {
      alert(e instanceof Error ? e.message : "Ошибка добавления в корзину");
    } finally {
      setCartLoading(false);
    }
  }

  async function handleUpdateQty(productId: number, quantity: number) {
    if (telegramId == null) return;

    try {
      setCartLoading(true);

      const nextCart =
        quantity <= 0
          ? await removeCartItem(telegramId, productId)
          : await updateCartItem(telegramId, productId, quantity);

      setCart(nextCart);
    } catch (e) {
      alert(e instanceof Error ? e.message : "Ошибка обновления корзины");
    } finally {
      setCartLoading(false);
    }
  }

  async function handleRemove(productId: number) {
    if (telegramId == null) return;

    try {
      setCartLoading(true);
      const nextCart = await removeCartItem(telegramId, productId);
      setCart(nextCart);
    } catch (e) {
      alert(e instanceof Error ? e.message : "Ошибка удаления");
    } finally {
      setCartLoading(false);
    }
  }

  async function handleClearCart() {
    if (telegramId == null) return;

    try {
      setCartLoading(true);
      const nextCart = await clearCart(telegramId);
      setCart(nextCart);
    } catch (e) {
      alert(e instanceof Error ? e.message : "Ошибка очистки корзины");
    } finally {
      setCartLoading(false);
    }
  }

  async function handleCheckout(data: { name: string; phone: string }) {
    if (telegramId == null) {
      setCheckoutError("Telegram ID не найден");
      return;
    }

    try {
      setCheckoutLoading(true);
      setCheckoutError(null);

      const result = await createOrder({
        telegram_id: telegramId,
        name: data.name,
        phone: data.phone,
      });

      setCreatedOrderId(result.order_id ?? result.id ?? null);
      await reloadCart();
      setScreen("success");
    } catch (e) {
      setCheckoutError(
        e instanceof Error ? e.message : "Не удалось оформить заказ",
      );
    } finally {
      setCheckoutLoading(false);
    }
  }

  function handleResetAfterSuccess() {
    setScreen("catalog");
    setCreatedOrderId(null);
    setCheckoutError(null);
  }

  function handleCloseWebApp() {
    const tg = getTelegramWebApp();
    tg?.close?.();
  }

  if (loading) {
    return <main className="mx-auto max-w-6xl p-4">Загрузка...</main>;
  }

  if (error) {
    return (
      <main className="mx-auto max-w-6xl p-4 text-red-700">Ошибка: {error}</main>
    );
  }

  return (
    <main className="mx-auto max-w-lg p-4 md:max-w-2xl md:p-6">
      <div className="mb-6">
        <h1 className="text-2xl font-bold">Магазин</h1>
        <p className="mt-1 text-sm text-neutral-500">
          {telegramId != null
            ? browserDemoId
              ? `Тестовый ID (браузер): ${telegramId}`
              : `Telegram ID: ${telegramId}`
            : "Идентификатор…"}
        </p>
      </div>

      <section className="grid gap-4">
        {screen === "catalog" && (
          <>
            <SearchBar value={search} onChange={setSearch} />

            <CategoryList
              categories={visibleCategories}
              selectedCategoryId={selectedCategoryId}
              onSelect={setSelectedCategoryId}
            />

            <ProductList
              products={filteredProducts}
              onAddToCart={handleAddToCart}
              cartBusy={cartLoading}
            />

            <button
              type="button"
              onClick={() => setScreen("cart")}
              className="rounded-xl border border-neutral-200 px-4 py-3"
            >
              Перейти в корзину
            </button>
          </>
        )}

        {screen === "cart" && (
          <>
            <div
              className={cartLoading ? "pointer-events-none opacity-70" : ""}
            >
              <CartPanel
                cart={cart}
                onIncrease={handleUpdateQty}
                onDecrease={handleUpdateQty}
                onRemove={handleRemove}
                onClear={handleClearCart}
              />
            </div>

            <button
              type="button"
              onClick={() => setScreen("checkout")}
              className="w-full rounded-xl bg-neutral-900 px-4 py-3 text-white"
            >
              Оформить заказ
            </button>
          </>
        )}

        {screen === "checkout" && (
          <>
            <CheckoutForm
              ref={checkoutFormRef}
              cart={cart}
              submitting={checkoutLoading}
              initialName={initialName}
              initialPhone={initialPhone}
              onSubmit={handleCheckout}
            />

            {checkoutError ? (
              <div className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">
                {checkoutError}
              </div>
            ) : null}
          </>
        )}

        {screen === "success" && (
          <OrderSuccess
            orderId={createdOrderId}
            onReset={handleResetAfterSuccess}
            onClose={handleCloseWebApp}
          />
        )}
      </section>
    </main>
  );
}
