"""Compatibility alias; use CustomerMiddleware from app.middlewares.customer."""

from app.middlewares.customer import CustomerMiddleware as RegistrationMiddleware

__all__ = ["RegistrationMiddleware"]
