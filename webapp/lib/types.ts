export type Category = {
  id: number;
  name: string;
  parent_id: number | null;
  sort_order: number;
};

export type Product = {
  id: number;
  name: string;
  description: string;
  price: string;
  category_id: number;
  image?: string | null;
};

/** Нормализованная строка корзины для UI (из Django: product_id, name, line_total). */
export type CartItem = {
  id: number;
  product: {
    id: number;
    name: string;
    price: string;
  };
  quantity: number;
  subtotal: string;
};

export type CartResponse = {
  items: CartItem[];
  total: string;
};

export type CreateOrderPayload = {
  telegram_id: number;
  name: string;
  phone: string;
};

/** Django: успех — `{ "order_id": <int> }` */
export type CreateOrderResponse = {
  order_id?: number;
  id?: number;
  ok?: boolean;
  message?: string;
  error?: string;
};

/** GET /api/customers/<telegram_id>/ — фактически отдаёт username, first_name, last_name, phone_number */
export type CustomerProfile = {
  telegram_id: number;
  username?: string;
  first_name?: string;
  last_name?: string;
  phone_number?: string;
  full_name?: string | null;
  name?: string | null;
  phone?: string | null;
};

export type ValidateInitResponse = {
  ok: boolean;
  telegram_id: number | null;
  auth_date?: number;
  start_param?: string | null;
  user?: {
    id?: number;
    first_name?: string;
    last_name?: string;
    username?: string;
  };
  error?: string;
};

export type OrderStatus =
  | "new"
  | "pending_payment"
  | "paid"
  | "processing"
  | "shipped"
  | "completed"
  | "canceled";

export type OrderItemSummary = {
  id: number;
  product_id?: number | null;
  product_name: string;
  price: string;
  quantity: number;
  line_total: string;
};

export type OrderSummary = {
  id: number;
  status: OrderStatus;
  created_at: string;
  total: string;
  items: OrderItemSummary[];
};
