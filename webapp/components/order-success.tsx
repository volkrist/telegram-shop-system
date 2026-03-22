"use client";

type Props = {
  orderId?: number | null;
  onReset: () => void;
  onClose?: () => void;
};

export function OrderSuccess({ orderId, onReset, onClose }: Props) {
  return (
    <div className="rounded-2xl border border-neutral-200 bg-white p-6 text-center">
      <div className="mb-3 text-2xl font-bold">Заказ оформлен</div>

      <p className="mb-2 text-sm text-neutral-600">
        Спасибо. Ваш заказ успешно отправлен.
      </p>

      {orderId ? (
        <p className="mb-5 text-sm text-neutral-600">Номер заказа: {orderId}</p>
      ) : null}

      <div className="flex flex-col gap-2">
        <button
          type="button"
          onClick={onReset}
          className="rounded-xl border border-neutral-200 px-4 py-2"
        >
          Вернуться в магазин
        </button>

        {onClose ? (
          <button
            type="button"
            onClick={onClose}
            className="rounded-xl bg-neutral-900 px-4 py-2 text-white"
          >
            Закрыть
          </button>
        ) : null}
      </div>
    </div>
  );
}
