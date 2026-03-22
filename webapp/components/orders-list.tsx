import type { OrderSummary } from "@/lib/types";

type OrdersListProps = {
  orders: OrderSummary[];
  loading?: boolean;
  error?: string | null;
};

function formatStatus(status: OrderSummary["status"]) {
  switch (status) {
    case "pending_payment":
      return "Ожидает оплаты";
    case "paid":
      return "Оплачен";
    case "shipped":
      return "Отправлен";
    case "completed":
      return "Завершён";
    case "canceled":
      return "Отменён";
    case "processing":
      return "В обработке";
    case "new":
      return "Новый";
    default:
      return status;
  }
}

function formatDate(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;

  return new Intl.DateTimeFormat("ru-RU", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

export function OrdersList({ orders, loading, error }: OrdersListProps) {
  if (loading) {
    return <div className="rounded-2xl border p-4">Загрузка заказов...</div>;
  }

  if (error) {
    return (
      <div className="rounded-2xl border p-4 text-red-700">
        Ошибка загрузки заказов: {error}
      </div>
    );
  }

  if (!orders.length) {
    return <div className="rounded-2xl border p-4">У вас пока нет заказов.</div>;
  }

  return (
    <div className="space-y-4">
      {orders.map((order) => (
        <section key={order.id} className="rounded-2xl border p-4 shadow-sm">
          <div className="mb-3 flex items-start justify-between gap-3">
            <div>
              <div className="text-base font-semibold">Заказ №{order.id}</div>
              <div
                className="text-sm"
                style={{ color: "var(--tg-hint-color)" }}
              >
                {formatDate(order.created_at)}
              </div>
            </div>

            <div className="rounded-full border px-3 py-1 text-sm">
              {formatStatus(order.status)}
            </div>
          </div>

          <div className="space-y-2">
            {(order.items ?? []).map((item) => (
              <div
                key={item.id}
                className="flex items-start justify-between gap-3 rounded-xl border p-3"
              >
                <div>
                  <div className="font-medium">{item.product_name}</div>
                  <div
                    className="text-sm"
                    style={{ color: "var(--tg-hint-color)" }}
                  >
                    {item.quantity} × {item.price}
                  </div>
                </div>

                <div className="text-sm font-medium">{item.line_total}</div>
              </div>
            ))}
          </div>

          <div className="mt-3 flex justify-end text-sm font-semibold">
            Итого: {order.total}
          </div>
        </section>
      ))}
    </div>
  );
}
