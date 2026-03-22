from __future__ import annotations

from typing import Any, Optional

import httpx

from app.config import settings


class ApiClient:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=10.0,
        )

    async def close(self) -> None:
        await self._client.aclose()

    async def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        response = await self._client.get(path, params=params)
        response.raise_for_status()
        try:
            return response.json()
        except ValueError as exc:
            raise httpx.DecodingError(
                f"Invalid JSON from {path}",
                request=response.request,
            ) from exc

    async def _post(self, path: str, payload: dict[str, Any]) -> Any:
        response = await self._client.post(path, json=payload)
        response.raise_for_status()
        try:
            return response.json()
        except ValueError as exc:
            raise httpx.DecodingError(
                f"Invalid JSON from {path}",
                request=response.request,
            ) from exc

    async def get_customer(self, telegram_id: int) -> Optional[dict[str, Any]]:
        try:
            return await self._get(f"/customers/{telegram_id}/")
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                return None
            raise

    async def upsert_customer(
        self,
        telegram_id: int,
        username: str | None = None,
        first_name: str | None = None,
        last_name: str | None = None,
        phone_number: str | None = None,
    ) -> dict[str, Any]:
        payload = {
            "telegram_id": telegram_id,
            "username": username or "",
            "first_name": first_name or "",
            "last_name": last_name or "",
            "phone_number": phone_number or "",
        }
        return await self._post("/customers/upsert/", payload)

    async def get_required_channels(self) -> list[dict[str, Any]]:
        data = await self._get("/required-channels/")
        items = data.get("items", [])
        return items if isinstance(items, list) else []

    async def get_settings(self) -> dict[str, Any]:
        return await self._get("/settings/")

    async def get_faq(self, query: str = "") -> list[dict[str, Any]]:
        data = await self._get("/faq/", params={"query": query})
        items = data.get("items", [])
        return items if isinstance(items, list) else []

    async def get_categories(self) -> list[dict[str, Any]]:
        data = await self._get("/categories/")
        items = data.get("items", [])
        return items if isinstance(items, list) else []

    async def get_products(self, category_id: int | None = None) -> list[dict[str, Any]]:
        params: dict[str, Any] = {}
        if category_id is not None:
            params["category_id"] = category_id

        data = await self._get("/products/", params=params)
        items = data.get("items", [])
        return items if isinstance(items, list) else []

    async def get_product(self, product_id: int) -> dict[str, Any] | None:
        try:
            return await self._get(f"/products/{product_id}/")
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                return None
            raise

    async def add_to_cart(
        self,
        telegram_id: int,
        product_id: int,
        quantity: int = 1,
    ) -> dict[str, Any]:
        return await self._post(
            "/cart/add/",
            {
                "telegram_id": telegram_id,
                "product_id": product_id,
                "quantity": quantity,
            },
        )

    async def get_cart(self, telegram_id: int) -> dict[str, Any]:
        """Полный ответ API: items, total."""
        return await self._get(f"/cart/{telegram_id}/")

    async def update_cart(self, product_id: int, telegram_id: int, quantity: int) -> None:
        await self._post(
            "/cart/update/",
            {
                "product_id": product_id,
                "telegram_id": telegram_id,
                "quantity": quantity,
            },
        )

    async def remove_from_cart(self, product_id: int, telegram_id: int) -> None:
        await self._post(
            "/cart/remove/",
            {
                "product_id": product_id,
                "telegram_id": telegram_id,
            },
        )

    async def clear_cart(self, telegram_id: int) -> None:
        await self._post("/cart/clear/", {"telegram_id": telegram_id})

    async def create_order(
        self,
        telegram_id: int,
        name: str,
        phone: str,
        address: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "telegram_id": telegram_id,
            "name": name,
            "phone": phone,
        }
        if address is not None:
            payload["address"] = address
        return await self._post("/orders/create/", payload)

    async def list_customer_orders(self, telegram_id: int) -> list[dict[str, Any]]:
        data = await self._get(f"/orders/customer/{telegram_id}/")
        items = data.get("items", [])
        return items if isinstance(items, list) else []

    async def mark_order_paid(self, order_id: int, telegram_id: int) -> dict[str, Any]:
        return await self._post(
            f"/orders/{order_id}/mark-paid/",
            {"telegram_id": telegram_id},
        )

    async def admin_set_order_status(
        self,
        order_id: int,
        status: str,
        admin_telegram_id: int,
    ) -> dict[str, Any]:
        return await self._post(
            f"/orders/{order_id}/admin-status/",
            {
                "status": status,
                "admin_telegram_id": admin_telegram_id,
            },
        )

    async def get_customers(self) -> list[dict[str, Any]]:
        data = await self._get("/customers/")
        items = data.get("items", [])
        return items if isinstance(items, list) else []

    async def get_all_customers(self) -> list[dict[str, Any]]:
        return await self.get_customers()

    async def get_pending_broadcasts(self) -> list[dict[str, Any]]:
        data = await self._get("/broadcasts/pending/")
        items = data.get("items", [])
        return items if isinstance(items, list) else []

    async def mark_broadcast_sent(
        self,
        broadcast_id: int,
        *,
        sent_count: int = 0,
        error_count: int = 0,
    ) -> dict[str, Any]:
        return await self._post(
            f"/broadcasts/{broadcast_id}/mark-sent/",
            {
                "sent_count": sent_count,
                "error_count": error_count,
            },
        )

    async def create_update_log(
        self,
        telegram_id: int,
        update_type: str,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return await self._post(
            "/update-logs/create/",
            {
                "telegram_id": telegram_id,
                "update_type": update_type,
                "payload": payload or {},
            },
        )

    async def admin_get_active_orders(self, admin_telegram_id: int) -> dict[str, Any]:
        return await self._get(
            "/orders/admin/active/",
            params={"admin_telegram_id": admin_telegram_id},
        )


api_client = ApiClient(settings.api_base_url)
