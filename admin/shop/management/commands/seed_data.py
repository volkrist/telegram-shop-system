from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.core.management.base import BaseCommand

from shop.models import BotSettings, Category, FAQ, Product, RequiredChannel


class Command(BaseCommand):
    help = "Seed demo data for Telegram shop (idempotent)."

    def handle(self, *args: Any, **options: Any) -> None:
        created_counts: dict[str, int] = {
            "categories": 0,
            "products": 0,
            "faq": 0,
            "required_channels": 0,
            "bot_settings": 0,
        }

        # 1. BotSettings
        settings = BotSettings.get_solo()
        if not settings.shop_name or settings.shop_name == "Telegram Shop Bot":
            settings.shop_name = "Demo Telegram Shop"
        if not settings.support_text:
            settings.support_text = "Support: @demo_support"
        settings.save()
        created_counts["bot_settings"] = 1
        self.stdout.write(self.style.SUCCESS("BotSettings ensured"))

        # 2. Categories
        category_names = ["Electronics", "Accessories", "Home"]
        categories: dict[str, Category] = {}

        for sort_order, name in enumerate(category_names):
            category, created = Category.objects.get_or_create(
                name=name,
                parent=None,
                defaults={
                    "is_active": True,
                    "sort_order": sort_order,
                },
            )
            categories[name] = category
            if created:
                created_counts["categories"] += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Categories ensured (created: {created_counts['categories']})",
            )
        )

        # 3. Products
        demo_products: list[tuple[str, str, str, Decimal]] = [
            ("Electronics", "Wireless Earbuds", "Compact wireless earbuds with noise cancelling.", Decimal("79.99")),
            ("Electronics", "Smart Watch", "Smart watch with heart rate monitor and notifications.", Decimal("149.99")),
            ("Accessories", "Phone Case", "Protective phone case with slim profile.", Decimal("19.99")),
            ("Accessories", "USB-C Cable", "Durable USB-C charging cable, 1.5m.", Decimal("9.99")),
            ("Home", "Desk Lamp", "Minimalist LED desk lamp with adjustable brightness.", Decimal("39.99")),
            ("Home", "Water Bottle", "Insulated stainless steel water bottle, 500ml.", Decimal("14.99")),
        ]

        for category_name, name, description, price in demo_products:
            category = categories[category_name]
            product, created = Product.objects.get_or_create(
                name=name,
                category=category,
                defaults={
                    "description": description,
                    "price": price,
                    "is_active": True,
                },
            )
            if created:
                created_counts["products"] += 1

            # ProductImage intentionally not created here.
            # Later real images can be attached via admin or migrations.

        self.stdout.write(
            self.style.SUCCESS(
                f"Products ensured (created: {created_counts['products']})",
            )
        )

        # 5. FAQ
        faq_items: list[tuple[str, str, bool]] = [
            (
                "How to place an order?",
                "Browse products, add them to cart and confirm your order in the bot.",
                True,
            ),
            (
                "How long does delivery take?",
                "Delivery usually takes 2–5 business days depending on your region.",
                False,
            ),
            (
                "Can I return a product?",
                "Yes, you can request a return within 14 days if the product is unused.",
                False,
            ),
        ]

        for sort_order, (question, answer, is_popular) in enumerate(faq_items):
            _, created = FAQ.objects.update_or_create(
                question=question,
                defaults={
                    "answer": answer,
                    "is_active": True,
                    "is_popular": is_popular,
                    "sort_order": sort_order,
                },
            )
            if created:
                created_counts["faq"] += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"FAQ ensured (created: {created_counts['faq']})",
            )
        )

        # 6. RequiredChannel
        _, created = RequiredChannel.objects.update_or_create(
            chat_id=-1001234567890,
            defaults={
                "title": "Main Channel",
                "username": "demo_channel",
                "invite_link": "https://t.me/demo_channel",
                "is_active": True,
            },
        )
        if created:
            created_counts["required_channels"] += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"RequiredChannel ensured (created: {created_counts['required_channels']})",
            )
        )

        # Summary
        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("Seed summary:"))
        for key, count in created_counts.items():
            self.stdout.write(f"  {key}: created {count}")

