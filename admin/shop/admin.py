import io

import openpyxl
from django.contrib import admin
from django.db.models import Sum
from django.http import HttpResponse

from .models import (
    BotSettings,
    Broadcast,
    CartItem,
    Category,
    Customer,
    FAQ,
    Order,
    OrderItem,
    Product,
    ProductImage,
    RequiredChannel,
    UpdateLog,
)
from .services.telegram_notify import send_telegram_message


def export_paid_orders_xlsx(modeladmin, request, queryset):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Paid Orders"

    ws.append(
        [
            "Order ID",
            "Telegram ID",
            "Customer",
            "Phone",
            "Status",
            "Total",
            "Created At",
        ],
    )

    paid_orders = queryset.filter(status=Order.OrderStatus.PAID).select_related("customer")

    for order in paid_orders:
        customer_name = " ".join(
            part
            for part in [
                order.customer.first_name,
                order.customer.last_name,
            ]
            if part
        ).strip()

        ws.append(
            [
                order.id,
                order.customer.telegram_id,
                customer_name,
                order.phone_number or order.customer.phone_number,
                order.status,
                str(order.total_amount),
                order.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            ],
        )

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    response = HttpResponse(
        buf.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = 'attachment; filename="paid_orders.xlsx"'
    return response


export_paid_orders_xlsx.short_description = "Экспорт оплаченных заказов в Excel"


class CustomerOrderInline(admin.TabularInline):
    model = Order
    extra = 0
    fields = ("id", "status", "total_amount", "created_at")
    readonly_fields = ("id", "status", "total_amount", "created_at")
    can_delete = False
    show_change_link = True


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = (
        "telegram_id",
        "username",
        "first_name",
        "last_name",
        "phone_number",
        "orders_count",
        "orders_total",
        "created_at",
    )
    list_filter = ("is_blocked", "created_at")
    search_fields = (
        "telegram_id",
        "username",
        "first_name",
        "last_name",
        "phone_number",
    )
    ordering = ("-created_at",)
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        ("Telegram", {"fields": ("telegram_id", "username")}),
        ("Profile", {"fields": ("first_name", "last_name", "phone_number", "is_blocked")}),
        ("Meta", {"fields": ("created_at", "updated_at")}),
    )
    inlines = (CustomerOrderInline,)

    @admin.display(description="Кол-во заказов")
    def orders_count(self, obj):
        return obj.orders.count()

    @admin.display(description="Сумма заказов")
    def orders_total(self, obj):
        return obj.orders.aggregate(total_sum=Sum("total_amount"))["total_sum"] or 0


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "parent", "is_active", "sort_order")
    list_filter = ("is_active",)
    search_fields = ("name",)
    ordering = ("sort_order", "id")
    autocomplete_fields = ("parent",)
    readonly_fields = ("created_at",)
    fieldsets = (
        ("Main", {"fields": ("name", "parent")}),
        ("Visibility", {"fields": ("is_active", "sort_order")}),
        ("Meta", {"fields": ("created_at",)}),
    )


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 0
    fields = ("image", "sort_order", "created_at")
    readonly_fields = ("created_at",)
    ordering = ("sort_order", "id")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "category", "price", "is_active", "created_at")
    list_filter = ("category", "is_active")
    search_fields = ("name", "description")
    ordering = ("-created_at",)
    autocomplete_fields = ("category",)
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        ("Main", {"fields": ("name", "category", "price")}),
        ("Description", {"fields": ("description",)}),
        ("Visibility", {"fields": ("is_active",)}),
        ("Meta", {"fields": ("created_at", "updated_at")}),
    )
    inlines = (ProductImageInline,)


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ("id", "customer", "product", "quantity", "updated_at")
    list_filter = ("created_at",)
    search_fields = ("customer__username", "customer__telegram_id", "product__name")
    ordering = ("-updated_at",)
    autocomplete_fields = ("customer", "product")
    readonly_fields = ("created_at", "updated_at")


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    autocomplete_fields = ("product",)
    fields = ("product", "product_name", "price", "quantity", "line_total")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "customer", "status", "total_amount", "phone_number", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("id", "customer__telegram_id", "full_name", "phone_number", "payment_id")
    ordering = ("-created_at",)
    autocomplete_fields = ("customer",)
    readonly_fields = ("created_at", "updated_at")
    actions = (
        export_paid_orders_xlsx,
        "mark_pending_payment",
        "mark_paid",
        "mark_processing",
        "mark_shipped",
        "mark_completed",
        "mark_canceled",
    )
    fieldsets = (
        ("Customer", {"fields": ("customer", "full_name", "phone_number", "address")}),
        ("Status & payment", {"fields": ("status", "total_amount", "payment_id", "payment_comment")}),
        ("Meta", {"fields": ("created_at", "updated_at")}),
    )
    inlines = (OrderItemInline,)

    def save_model(self, request, obj, form, change):
        old_status = None

        if change and obj.pk:
            old = Order.objects.filter(pk=obj.pk).select_related("customer").first()
            if old:
                old_status = old.status

        super().save_model(request, obj, form, change)

        if change and old_status and old_status != obj.status:
            customer = obj.customer
            if customer and customer.telegram_id:
                send_telegram_message(
                    chat_id=customer.telegram_id,
                    text=(
                        f"Статус вашего заказа №{obj.id} изменён.\n"
                        f"Новый статус: {obj.get_status_display()}"
                    ),
                )

    @admin.action(description="Set status: Pending payment")
    def mark_pending_payment(self, request, queryset):
        queryset.update(status=Order.OrderStatus.PENDING_PAYMENT)

    @admin.action(description="Set status: Paid")
    def mark_paid(self, request, queryset):
        queryset.update(status=Order.OrderStatus.PAID)

    @admin.action(description="Set status: Processing")
    def mark_processing(self, request, queryset):
        queryset.update(status=Order.OrderStatus.PROCESSING)

    @admin.action(description="Set status: Shipped")
    def mark_shipped(self, request, queryset):
        queryset.update(status=Order.OrderStatus.SHIPPED)

    @admin.action(description="Set status: Completed")
    def mark_completed(self, request, queryset):
        queryset.update(status=Order.OrderStatus.COMPLETED)

    @admin.action(description="Set status: Canceled")
    def mark_canceled(self, request, queryset):
        queryset.update(status=Order.OrderStatus.CANCELED)


@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = (
        "question",
        "is_active",
        "is_popular",
        "sort_order",
        "created_at",
    )
    list_filter = ("is_active", "is_popular")
    search_fields = ("question", "answer")
    list_editable = ("is_active", "is_popular", "sort_order")
    ordering = ("sort_order", "id")
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        ("Content", {"fields": ("question", "answer")}),
        ("Display", {"fields": ("is_active", "is_popular", "sort_order")}),
        ("Meta", {"fields": ("created_at", "updated_at")}),
    )


@admin.register(Broadcast)
class BroadcastAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "text_preview",
        "has_image",
        "status",
        "sent_count",
        "error_count",
        "created_at",
    )
    list_filter = ("status", "created_at")
    search_fields = ("title", "text")
    ordering = ("-created_at",)
    readonly_fields = ("sent_count", "error_count", "created_at", "updated_at")
    fieldsets = (
        ("Message", {"fields": ("title", "text", "image")}),
        ("State", {"fields": ("status", "sent_count", "error_count")}),
        ("Meta", {"fields": ("created_at", "updated_at")}),
    )

    @admin.display(description="Текст")
    def text_preview(self, obj):
        text = obj.text or ""
        return text[:60] + ("…" if len(text) > 60 else "")

    @admin.display(description="Картинка", boolean=True)
    def has_image(self, obj):
        return bool(obj.image)


@admin.register(BotSettings)
class BotSettingsAdmin(admin.ModelAdmin):
    list_display = ("id", "shop_name", "admin_chat_id", "updated_at")
    readonly_fields = ("updated_at",)
    fieldsets = (
        ("Main", {"fields": ("shop_name", "admin_chat_id", "support_text")}),
        ("Meta", {"fields": ("updated_at",)}),
    )

    def has_add_permission(self, request):
        if BotSettings.objects.exists():
            return False
        return super().has_add_permission(request)

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(RequiredChannel)
class RequiredChannelAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "chat_id", "username", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("title", "chat_id", "username")
    ordering = ("id",)
    readonly_fields = ("created_at",)
    fieldsets = (
        ("Channel", {"fields": ("title", "chat_id", "username", "invite_link")}),
        ("Visibility", {"fields": ("is_active",)}),
        ("Meta", {"fields": ("created_at",)}),
    )


@admin.register(UpdateLog)
class UpdateLogAdmin(admin.ModelAdmin):
    list_display = ("id", "telegram_id", "update_type", "created_at")
    list_filter = ("update_type", "created_at")
    search_fields = ("telegram_id", "update_type")
    ordering = ("-created_at",)
    readonly_fields = ("telegram_id", "update_type", "payload", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
