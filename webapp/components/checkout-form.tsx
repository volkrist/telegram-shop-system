"use client";

import {
  type ForwardedRef,
  forwardRef,
  useCallback,
  useEffect,
  useImperativeHandle,
  useMemo,
  useState,
} from "react";
import type { CartResponse } from "@/lib/types";

export type CheckoutFormHandle = {
  submit: () => Promise<boolean>;
};

type Props = {
  cart: CartResponse | null;
  submitting: boolean;
  initialName?: string;
  initialPhone?: string;
  onSubmit: (data: { name: string; phone: string }) => Promise<void>;
};

function CheckoutFormInner(
  {
    cart,
    submitting,
    initialName = "",
    initialPhone = "",
    onSubmit,
  }: Props,
  ref: ForwardedRef<CheckoutFormHandle>,
) {
  const [name, setName] = useState(initialName);
  const [phone, setPhone] = useState(initialPhone);
  const [touched, setTouched] = useState(false);
  const [nameDirty, setNameDirty] = useState(false);
  const [phoneDirty, setPhoneDirty] = useState(false);

  useEffect(() => {
    if (!nameDirty && initialName) {
      setName(initialName);
    }
  }, [initialName, nameDirty]);

  useEffect(() => {
    if (!phoneDirty && initialPhone) {
      setPhone(initialPhone);
    }
  }, [initialPhone, phoneDirty]);

  const hasItems = (cart?.items?.length ?? 0) > 0;

  const errors = useMemo(() => {
    const next: { name?: string; phone?: string } = {};

    if (!name.trim()) {
      next.name = "Введите имя";
    }

    if (!phone.trim()) {
      next.phone = "Введите телефон";
    } else if (phone.trim().length < 6) {
      next.phone = "Телефон слишком короткий";
    }

    return next;
  }, [name, phone]);

  const isValid = Object.keys(errors).length === 0 && hasItems;

  const submitInternal = useCallback(async (): Promise<boolean> => {
    setTouched(true);

    if (!isValid) return false;

    await onSubmit({
      name: name.trim(),
      phone: phone.trim(),
    });

    return true;
  }, [isValid, name, phone, onSubmit]);

  useImperativeHandle(
    ref,
    () => ({
      submit: submitInternal,
    }),
    [submitInternal],
  );

  return (
    <div className="rounded-2xl border border-neutral-200 bg-white p-4">
      <h2 className="mb-4 text-lg font-semibold">Оформление заказа</h2>

      {!hasItems && (
        <div className="mb-4 rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm">
          Корзина пустая. Добавьте товары перед оформлением.
        </div>
      )}

      <div className="mb-3">
        <label className="mb-1 block text-sm font-medium">Имя</label>
        <input
          value={name}
          onChange={(e) => {
            setName(e.target.value);
            setNameDirty(true);
          }}
          placeholder="Введите имя"
          className="w-full rounded-xl border border-neutral-200 px-3 py-2 outline-none focus:border-neutral-400"
        />
        {touched && errors.name && (
          <p className="mt-1 text-sm text-red-600">{errors.name}</p>
        )}
      </div>

      <div className="mb-4">
        <label className="mb-1 block text-sm font-medium">Телефон</label>
        <input
          value={phone}
          onChange={(e) => {
            setPhone(e.target.value);
            setPhoneDirty(true);
          }}
          placeholder="Введите телефон"
          className="w-full rounded-xl border border-neutral-200 px-3 py-2 outline-none focus:border-neutral-400"
        />
        {touched && errors.phone && (
          <p className="mt-1 text-sm text-red-600">{errors.phone}</p>
        )}
      </div>

      <button
        type="button"
        onClick={() => void submitInternal()}
        disabled={!isValid || submitting}
        className="w-full rounded-xl bg-neutral-900 px-4 py-3 text-white disabled:opacity-50"
      >
        {submitting ? "Оформляем..." : "Оформить заказ"}
      </button>
    </div>
  );
}

export const CheckoutForm = forwardRef(CheckoutFormInner);
CheckoutForm.displayName = "CheckoutForm";
