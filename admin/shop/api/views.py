import json

from django.conf import settings
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.db.models import F, Sum
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from shop.api.telegram_auth import TelegramInitDataError, validate_telegram_init_data
from shop.models import (
    BotSettings,
    Broadcast,
    CartItem,
    Category,
    Customer,
    FAQ,
    Order,
    OrderItem,
    Product,
    RequiredChannel,
    UpdateLog,
)


def get_categories(request):
    qs = Category.objects.filter(is_active=True).order_by("sort_order", "id")

    data = [
        {
            "id": c.id,
            "name": c.name,
            "parent_id": c.parent_id,
            "sort_order": c.sort_order,
        }
        for c in qs
    ]

    return JsonResponse({"items": data})


def get_products(request):
    category_id = request.GET.get("category_id")

    qs = Product.objects.filter(is_active=True)

    if category_id:
        qs = qs.filter(category_id=category_id)

    data = [
        {
            "id": p.id,
            "name": p.name,
            "description": p.description,
            "price": str(p.price),
            "category_id": p.category_id,
            "image": p.images.first().image.url if p.images.exists() else None,
        }
        for p in qs
    ]

    return JsonResponse({"items": data})


def get_product_detail(request, product_id):
    try:
        p = Product.objects.get(id=product_id, is_active=True)
    except Product.DoesNotExist:
        return JsonResponse({"error": "Not found"}, status=404)

    images = [img.image.url for img in p.images.all()]

    data = {
        "id": p.id,
        "name": p.name,
        "description": p.description,
        "price": str(p.price),
        "category_id": p.category_id,
        "images": images,
    }

    return JsonResponse(data)


@csrf_exempt
@require_POST
def validate_webapp_init(request):
    try:
        data = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    init_data = (data.get("init_data") or "").strip()

    try:
        result = validate_telegram_init_data(
            init_data=init_data,
            bot_token=settings.BOT_TOKEN,
            max_age_seconds=settings.TELEGRAM_WEBAPP_AUTH_MAX_AGE,
        )
    except TelegramInitDataError as exc:
        return JsonResponse({"ok": False, "error": str(exc)}, status=400)

    user = result.get("user") or {}
    telegram_id = user.get("id")

    return JsonResponse(
        {
            "ok": True,
            "telegram_id": telegram_id,
            "user": user,
            "auth_date": result.get("auth_date"),
            "start_param": result.get("start_param"),
        }
    )


def get_cart(request, telegram_id):
    try:
        customer = Customer.objects.get(telegram_id=telegram_id)
    except Customer.DoesNotExist:
        return JsonResponse({"items": [], "total": "0"})

    items = CartItem.objects.filter(customer=customer).select_related("product")

    result = []
    total = 0

    for item in items:
        line_total = item.product.price * item.quantity
        total += line_total

        result.append(
            {
                "product_id": item.product.id,
                "name": item.product.name,
                "price": str(item.product.price),
                "quantity": item.quantity,
                "line_total": str(line_total),
            }
        )

    return JsonResponse(
        {
            "items": result,
            "total": str(total),
        }
    )


@csrf_exempt
def add_to_cart(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    try:
        data = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    telegram_id = data.get("telegram_id")
    product_id = data.get("product_id")
    quantity = data.get("quantity", 1)

    if telegram_id is None or product_id is None:
        return JsonResponse({"error": "telegram_id and product_id are required"}, status=400)

    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        return JsonResponse({"error": "quantity must be an integer"}, status=400)

    if quantity <= 0:
        return JsonResponse({"error": "quantity must be greater than zero"}, status=400)

    customer, _ = Customer.objects.get_or_create(telegram_id=telegram_id)
    try:
        product = Product.objects.get(id=product_id, is_active=True)
    except Product.DoesNotExist:
        return JsonResponse({"error": "Product not found"}, status=404)

    item, created = CartItem.objects.get_or_create(
        customer=customer,
        product=product,
        defaults={"quantity": quantity},
    )

    if not created:
        item.quantity = F("quantity") + quantity
        item.save(update_fields=["quantity"])
        item.refresh_from_db(fields=["quantity"])

    return JsonResponse({"ok": True, "quantity": item.quantity})


@csrf_exempt
def update_cart_item(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    try:
        data = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    telegram_id = data.get("telegram_id")
    product_id = data.get("product_id")
    quantity = data.get("quantity")

    if telegram_id is None or product_id is None or quantity is None:
        return JsonResponse({"error": "telegram_id, product_id and quantity are required"}, status=400)

    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        return JsonResponse({"error": "quantity must be an integer"}, status=400)

    try:
        customer = Customer.objects.get(telegram_id=telegram_id)
    except Customer.DoesNotExist:
        return JsonResponse({"error": "Customer not found"}, status=404)

    try:
        item = CartItem.objects.get(customer=customer, product_id=product_id)
    except CartItem.DoesNotExist:
        return JsonResponse({"error": "Cart item not found"}, status=404)

    if quantity <= 0:
        item.delete()
        return JsonResponse({"ok": True, "deleted": True})

    item.quantity = quantity
    item.save(update_fields=["quantity"])

    return JsonResponse({"ok": True, "deleted": False})


@csrf_exempt
def remove_from_cart(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    try:
        data = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    telegram_id = data.get("telegram_id")
    product_id = data.get("product_id")

    if telegram_id is None or product_id is None:
        return JsonResponse({"error": "telegram_id and product_id are required"}, status=400)

    try:
        customer = Customer.objects.get(telegram_id=telegram_id)
    except Customer.DoesNotExist:
        # idempotent behaviour
        return JsonResponse({"ok": True})

    CartItem.objects.filter(customer=customer, product_id=product_id).delete()

    return JsonResponse({"ok": True})


@csrf_exempt
def clear_cart(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    try:
        data = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    telegram_id = data.get("telegram_id")

    if telegram_id is None:
        return JsonResponse({"error": "telegram_id is required"}, status=400)

    try:
        customer = Customer.objects.get(telegram_id=telegram_id)
    except Customer.DoesNotExist:
        # idempotent behaviour
        return JsonResponse({"ok": True})

    CartItem.objects.filter(customer=customer).delete()

    return JsonResponse({"ok": True})


@csrf_exempt
def create_order(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    try:
        data = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    telegram_id = data.get("telegram_id")
    full_name = data.get("full_name") or data.get("name")
    address = (data.get("address") or "").strip() or "—"
    phone = data.get("phone")

    if not telegram_id or not full_name:
        return JsonResponse({"error": "telegram_id and full_name (or name) are required"}, status=400)

    try:
        customer = Customer.objects.get(telegram_id=telegram_id)
    except Customer.DoesNotExist:
        return JsonResponse({"error": "Customer not found"}, status=404)

    cart_items = CartItem.objects.filter(customer=customer).select_related("product")

    if not cart_items.exists():
        return JsonResponse({"error": "Cart empty"}, status=400)

    phone_number = (str(phone).strip() if phone is not None else "") or (customer.phone_number or "")

    with transaction.atomic():
        order = Order.objects.create(
            customer=customer,
            full_name=full_name,
            phone_number=phone_number,
            address=address,
            status=Order.OrderStatus.PENDING_PAYMENT,
        )

        total = 0

        for item in cart_items:
            price = item.product.price
            line_total = price * item.quantity
            total += line_total

            OrderItem.objects.create(
                order=order,
                product=item.product,
                product_name=item.product.name,
                price=price,
                quantity=item.quantity,
                line_total=line_total,
            )

        order.total_amount = total
        order.save(update_fields=["total_amount"])

        cart_items.delete()

    return JsonResponse({"order_id": order.id})


@require_GET
def list_customer_orders(request, telegram_id: int):
    customer = Customer.objects.filter(telegram_id=telegram_id).first()
    if not customer:
        return JsonResponse({"items": []})

    orders = (
        Order.objects.filter(customer=customer)
        .order_by("-id")[:30]
        .prefetch_related("items")
    )
    data = []
    for o in orders:
        line_items = [
            {
                "id": li.id,
                "product_id": li.product_id,
                "product_name": li.product_name,
                "price": str(li.price),
                "quantity": li.quantity,
                "line_total": str(li.line_total),
            }
            for li in o.items.all()
        ]
        data.append(
            {
                "id": o.id,
                "status": o.status,
                "total": str(o.total_amount),
                "created_at": o.created_at.isoformat(),
                "items": line_items,
            }
        )
    return JsonResponse({"items": data})


@csrf_exempt
@require_POST
def order_mark_paid(request, order_id: int):
    try:
        data = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    tid = data.get("telegram_id")
    if tid is None:
        return JsonResponse({"error": "telegram_id is required"}, status=400)

    order = get_object_or_404(Order, pk=order_id)

    if int(order.customer.telegram_id) != int(tid):
        return JsonResponse({"error": "Forbidden"}, status=403)

    if order.status != Order.OrderStatus.PENDING_PAYMENT:
        return JsonResponse(
            {"error": "Order is not awaiting payment"},
            status=400,
        )

    order.status = Order.OrderStatus.PAID
    order.save(update_fields=["status", "updated_at"])
    return JsonResponse({"ok": True})


@csrf_exempt
@require_POST
def order_admin_set_status(request, order_id: int):
    try:
        data = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    status_req = (data.get("status") or "").strip()
    admin_tid = data.get("admin_telegram_id")
    if admin_tid is None:
        return JsonResponse({"error": "admin_telegram_id is required"}, status=400)

    bot_settings = BotSettings.get_solo()
    if bot_settings.admin_chat_id is None:
        return JsonResponse({"error": "admin not configured"}, status=403)
    if int(bot_settings.admin_chat_id) != int(admin_tid):
        return JsonResponse({"error": "Forbidden"}, status=403)

    allowed = {
        Order.OrderStatus.SHIPPED,
        Order.OrderStatus.CANCELED,
    }
    if status_req not in allowed:
        return JsonResponse({"error": "invalid status"}, status=400)

    order = get_object_or_404(Order, pk=order_id)
    order.status = status_req
    order.save(update_fields=["status", "updated_at"])
    return JsonResponse({"ok": True})


@require_GET
def get_faq(request):
    query = (request.GET.get("query") or "").strip()

    qs = FAQ.objects.filter(is_active=True)

    if query:
        qs = qs.filter(question__icontains=query)
    else:
        qs = qs.filter(is_popular=True)

    qs = qs.order_by("sort_order", "id")[:20]

    items = [
        {
            "id": f.id,
            "question": f.question,
            "answer": f.answer,
        }
        for f in qs
    ]

    return JsonResponse({"items": items})


def get_settings(request):
    settings = BotSettings.get_solo()

    return JsonResponse(
        {
            "shop_name": settings.shop_name,
            "support_text": settings.support_text,
            "admin_chat_id": settings.admin_chat_id,
        }
    )


def get_required_channels(request):
    qs = RequiredChannel.objects.filter(is_active=True)

    data = [
        {
            "chat_id": c.chat_id,
            "title": c.title,
            "username": c.username,
            "invite_link": c.invite_link,
        }
        for c in qs
    ]

    return JsonResponse({"items": data})


@require_GET
def get_customers(request):
    qs = Customer.objects.filter(is_blocked=False).order_by("id")
    items = []
    for customer in qs:
        if not customer.telegram_id:
            continue
        full_name = f"{customer.first_name} {customer.last_name}".strip()
        items.append(
            {
                "id": customer.id,
                "telegram_id": customer.telegram_id,
                "full_name": full_name or customer.username or str(customer.telegram_id),
                "phone_number": customer.phone_number,
            }
        )
    return JsonResponse({"items": items})


@require_GET
def get_pending_broadcasts(request):
    qs = Broadcast.objects.filter(status=Broadcast.BroadcastStatus.READY).order_by("id")
    items = []
    for b in qs:
        image_url = None
        if b.image:
            image_url = request.build_absolute_uri(b.image.url)
        items.append(
            {
                "id": b.id,
                "title": b.title,
                "text": b.text,
                "message": b.text,
                "image": image_url,
            }
        )
    return JsonResponse({"items": items})


@csrf_exempt
@require_POST
def mark_broadcast_sent(request, broadcast_id: int):
    try:
        broadcast = Broadcast.objects.get(id=broadcast_id)
    except Broadcast.DoesNotExist:
        return JsonResponse({"detail": "Broadcast not found."}, status=404)

    sent_count = 0
    error_count = 0
    try:
        data = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        data = {}
    if isinstance(data, dict):
        try:
            sent_count = int(data.get("sent_count", 0))
        except (TypeError, ValueError):
            sent_count = 0
        try:
            error_count = int(data.get("error_count", 0))
        except (TypeError, ValueError):
            error_count = 0

    broadcast.status = Broadcast.BroadcastStatus.SENT
    broadcast.sent_count = max(0, sent_count)
    broadcast.error_count = max(0, error_count)
    broadcast.save()

    return JsonResponse({"ok": True})


@require_GET
def admin_active_orders(request):
    admin_telegram_id = request.GET.get("admin_telegram_id")

    bot_settings = BotSettings.get_solo()

    if not admin_telegram_id or str(bot_settings.admin_chat_id) != str(admin_telegram_id):
        return JsonResponse({"error": "Forbidden"}, status=403)

    orders = (
        Order.objects.filter(
            status__in=[
                Order.OrderStatus.PENDING_PAYMENT,
                Order.OrderStatus.PAID,
                Order.OrderStatus.SHIPPED,
            ]
        )
        .select_related("customer")
        .order_by("-created_at")
    )

    data = []
    for o in orders:
        customer = o.customer
        name = f"{customer.first_name} {customer.last_name}".strip()
        data.append(
            {
                "id": o.id,
                "status": o.status,
                "total": str(o.total_amount),
                "created_at": o.created_at.isoformat(),
                "customer": {
                    "telegram_id": customer.telegram_id,
                    "name": name,
                },
            }
        )

    return JsonResponse({"items": data})


@csrf_exempt
@require_POST
def create_update_log(request):
    try:
        data = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    telegram_id = data.get("telegram_id")
    update_type = data.get("update_type")
    payload = data.get("payload") or {}
    if not isinstance(payload, dict):
        payload = {}

    if telegram_id is None or not update_type:
        return JsonResponse(
            {"error": "telegram_id and update_type are required"},
            status=400,
        )

    try:
        telegram_id = int(telegram_id)
    except (TypeError, ValueError):
        return JsonResponse({"error": "telegram_id must be an integer"}, status=400)

    update_type = str(update_type)[:64]

    log = UpdateLog.objects.create(
        telegram_id=telegram_id,
        update_type=update_type,
        payload=payload,
    )

    return JsonResponse({"ok": True, "id": log.id})


def _customer_to_dict(customer: Customer) -> dict:
    return {
        "telegram_id": customer.telegram_id,
        "username": customer.username,
        "first_name": customer.first_name,
        "last_name": customer.last_name,
        "phone_number": customer.phone_number,
    }


def get_customer(request, telegram_id: int):
    try:
        customer = Customer.objects.get(telegram_id=telegram_id)
    except Customer.DoesNotExist:
        return JsonResponse({"error": "Not found"}, status=404)

    return JsonResponse(_customer_to_dict(customer))


@csrf_exempt
def upsert_customer(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    try:
        data = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    telegram_id = data.get("telegram_id")
    if telegram_id is None:
        return JsonResponse({"error": "telegram_id is required"}, status=400)

    username = data.get("username") or ""
    first_name = data.get("first_name") or ""
    last_name = data.get("last_name") or ""
    phone_number = (data.get("phone_number") or "").strip()

    try:
        customer = Customer.objects.get(telegram_id=telegram_id)
    except Customer.DoesNotExist:
        customer = Customer.objects.create(
            telegram_id=telegram_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
            phone_number=phone_number,
        )
    else:
        customer.username = username
        customer.first_name = first_name
        customer.last_name = last_name
        if phone_number:
            customer.phone_number = phone_number
        update_fields = ["username", "first_name", "last_name", "updated_at"]
        if phone_number:
            update_fields.append("phone_number")
        customer.save(update_fields=update_fields)

    return JsonResponse(_customer_to_dict(customer))

