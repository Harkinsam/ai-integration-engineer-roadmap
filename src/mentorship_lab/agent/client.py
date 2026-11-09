"""
Agent HTTP Client

Async HTTP client for calling the backend FastAPI endpoints.
All tools use this client to communicate with the commerce APIs.
"""

import logging
import os
from typing import Any, Dict, Optional

import httpx

from mentorship_lab.config import settings

logger = logging.getLogger(__name__)


class BackendClient:
    """
    HTTP client for backend API calls.

    Features:
    - Base URL from settings
    - Timeout configuration
    - Automatic error handling
    - Request/response logging
    """

    def __init__(self, base_url: Optional[str] = None, timeout: float = 30.0):
        # Default to direct local loopback for internal tools to avoid external tunnel/internet overhead
        port = os.getenv("PORT") or str(settings.app_port)
        url = base_url or os.getenv("INTERNAL_API_URL") or f"http://127.0.0.1:{port}"
        if "localhost" in url:
            url = url.replace("localhost", "127.0.0.1")
        self.base_url = url
        self.timeout = httpx.Timeout(timeout)
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self.timeout,
                headers={"Content-Type": "application/json"},
            )
        return self._client

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def _request(
        self,
        method: str,
        path: str,
        json_data: Optional[Dict] = None,
        params: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        """Make HTTP request with error handling."""
        client = await self._get_client()
        url = f"{self.base_url}{path}"

        try:
            logger.debug("HTTP %s %s | params=%s | json=%s", method, path, params, json_data)
            response = await client.request(method, url, json=json_data, params=params)
            response.raise_for_status()
            data = response.json()
            logger.debug("HTTP %s %s -> %s", method, path, response.status_code)
            return data
        except httpx.HTTPStatusError as e:
            logger.error("HTTP %s %s failed: %s | Response: %s", method, path, e.response.status_code, e.response.text)
            raise
        except httpx.RequestError as e:
            logger.error("HTTP %s %s request error: %s", method, path, e)
            raise

    # =========================================================================
    # Product Search & Detail
    # =========================================================================

    async def search_products(
        self,
        query: str,
        top_k: int = 5,
        category: Optional[str] = None,
        min_price: Optional[int] = None,
        max_price: Optional[int] = None,
        in_stock_only: bool = False,
    ) -> Dict[str, Any]:
        """Call POST /search/semantic"""
        payload = {
            "query": query,
            "top_k": top_k,
        }
        filters = {}
        if category:
            filters["category"] = category
        if min_price is not None:
            filters["min_price"] = min_price
        if max_price is not None:
            filters["max_price"] = max_price
        if in_stock_only:
            filters["in_stock_only"] = in_stock_only
        if filters:
            payload["filters"] = filters

        return await self._request("POST", "/search/semantic", json_data=payload)

    async def get_product(self, product_id: int) -> Dict[str, Any]:
        """Call GET /products/{id}"""
        return await self._request("GET", f"/products/{product_id}")

    # =========================================================================
    # Cart Operations
    # =========================================================================

    async def add_to_cart(
        self,
        product_id: int,
        quantity: int = 1,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Call POST /cart/items"""
        payload = {"product_id": product_id, "quantity": quantity}
        params = {"user_id": user_id} if user_id else None
        return await self._request("POST", "/cart/items", json_data=payload, params=params)

    async def get_cart(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        """Call GET /cart"""
        params = {"user_id": user_id} if user_id else None
        return await self._request("GET", "/cart", params=params)

    # =========================================================================
    # Checkout & Orders
    # =========================================================================

    async def initiate_checkout(
        self,
        customer_email: str,
        customer_name: str,
        customer_phone: str,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Call POST /cart/checkout/initiate"""
        uid = user_id or customer_name or "anonymous"
        payload = {
            "customer_email": customer_email,
            "customer_name": customer_name,
            "customer_phone": customer_phone,
        }
        params = {"user_id": uid}
        return await self._request("POST", "/cart/checkout/initiate", json_data=payload, params=params)

    async def get_order(self, order_id: int) -> Dict[str, Any]:
        """Call GET /orders/{id}"""
        return await self._request("GET", f"/orders/{order_id}")

    # =========================================================================
    # Payment Verification (Flutterwave)
    # =========================================================================

    async def verify_payment(self, tx_ref: str) -> Dict[str, Any]:
        """Call GET /payments/verify/{tx_ref}"""
        return await self._request("GET", f"/payments/verify/{tx_ref}")


# Global client instance (singleton pattern)
_backend_client: Optional[BackendClient] = None


def get_backend_client() -> BackendClient:
    """Get or create the global backend client."""
    global _backend_client
    if _backend_client is None:
        _backend_client = BackendClient()
    return _backend_client


async def close_backend_client() -> None:
    """Close the global backend client (for shutdown)."""
    global _backend_client
    if _backend_client:
        await _backend_client.close()
        _backend_client = None