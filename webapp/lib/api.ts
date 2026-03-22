import type {
  CartResponse,
  Category,
  CreateOrderPayload,
  CreateOrderResponse,
  CustomerProfile,
  OrderSummary,
  Product,
  ValidateInitResponse,
} from "./types";

const API_PREFIX = "/api";

type DjangoCartLine = {
  product_id: number;
  name: string;
  price: string;
  quantity: number;
  line_total: string;
};

function normalizeCart(raw: {
  items?: DjangoCartLine[];
  total?: string;
}): CartResponse {
  return {
    items: (raw.items ?? []).map((line) => ({
      id: line.product_id,
      product: {
        id: line.product_id,
        name: line.name,
        price: line.price,
      },
      quantity: line.quantity,
      subtotal: line.line_total,
    })),
    total: raw.total ?? "0",
  };
}

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_PREFIX}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options?.headers || {}),
    },
    cache: "no-store",
  });

  const data: unknown = await response.json().catch(() => null);

  if (!response.ok) {
    const obj = data && typeof data === "object" ? (data as Record<string, unknown>) : null;
    const message =
      (typeof obj?.detail === "string" && obj.detail) ||
      (typeof obj?.error === "string" && obj.error) ||
      (typeof obj?.message === "string" && obj.message) ||
      `Request failed: ${response.status}`;
    throw new Error(message);
  }

  return data as T;
}

export async function fetchCategories(): Promise<Category[]> {
  const data = await apiFetch<{ items: Category[] }>("/categories/");
  return data.items ?? [];
}

export async function fetchProducts(): Promise<Product[]> {
  const data = await apiFetch<{ items: Product[] }>("/products/");
  return data.items ?? [];
}

export async function fetchCart(telegramId: number): Promise<CartResponse> {
  const raw = await apiFetch<{
    items?: DjangoCartLine[];
    total?: string;
  }>(`/cart/${telegramId}/`);
  return normalizeCart(raw);
}

export async function fetchCustomerProfile(
  telegramId: number,
): Promise<CustomerProfile | null> {
  try {
    return await apiFetch<CustomerProfile>(`/customers/${telegramId}/`);
  } catch (e) {
    if (
      e instanceof Error &&
      (/not found/i.test(e.message) || /\b404\b/.test(e.message))
    ) {
      return null;
    }
    throw e;
  }
}

export async function addToCart(
  telegramId: number,
  productId: number,
  quantity = 1,
): Promise<CartResponse> {
  await apiFetch<{ ok?: boolean }>("/cart/add/", {
    method: "POST",
    body: JSON.stringify({
      telegram_id: telegramId,
      product_id: productId,
      quantity,
    }),
  });
  return fetchCart(telegramId);
}

export async function updateCartItem(
  telegramId: number,
  productId: number,
  quantity: number,
): Promise<CartResponse> {
  await apiFetch<{ ok?: boolean }>("/cart/update/", {
    method: "POST",
    body: JSON.stringify({
      telegram_id: telegramId,
      product_id: productId,
      quantity,
    }),
  });
  return fetchCart(telegramId);
}

export async function removeCartItem(
  telegramId: number,
  productId: number,
): Promise<CartResponse> {
  await apiFetch<{ ok?: boolean }>("/cart/remove/", {
    method: "POST",
    body: JSON.stringify({
      telegram_id: telegramId,
      product_id: productId,
    }),
  });
  return fetchCart(telegramId);
}

export async function clearCart(telegramId: number): Promise<CartResponse> {
  await apiFetch<{ ok?: boolean }>("/cart/clear/", {
    method: "POST",
    body: JSON.stringify({ telegram_id: telegramId }),
  });
  return fetchCart(telegramId);
}

export async function createOrder(
  payload: CreateOrderPayload,
): Promise<CreateOrderResponse> {
  return apiFetch<CreateOrderResponse>("/orders/create/", {
    method: "POST",
    body: JSON.stringify({
      telegram_id: payload.telegram_id,
      name: payload.name,
      phone: payload.phone,
    }),
  });
}

export async function validateTelegramInitData(
  initData: string,
): Promise<ValidateInitResponse> {
  return apiFetch<ValidateInitResponse>("/webapp/validate-init/", {
    method: "POST",
    body: JSON.stringify({
      init_data: initData,
    }),
  });
}

export async function fetchCustomerOrders(
  telegramId: number,
): Promise<OrderSummary[]> {
  const data = await apiFetch<{ items: OrderSummary[] }>(
    `/orders/customer/${telegramId}/`,
  );
  return data.items ?? [];
}
