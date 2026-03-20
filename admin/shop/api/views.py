import json

from django.db import transaction
from django.db.models import F, Sum
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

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


def get_faq(request):
    query = request.GET.get("query", "")

    qs = FAQ.objects.filter(is_active=True)

    if query:
        qs = qs.filter(question__icontains=query)

    data = [
        {
            "question": f.question,
            "answer": f.answer,
        }
        for f in qs[:20]
    ]

    return JsonResponse({"items": data})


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
    items = [
        {
            "id": b.id,
            "title": b.title,
            "message": b.text,
        }
        for b in qs
    ]
    return JsonResponse({"items": items})


@csrf_exempt
@require_POST
def mark_broadcast_sent(request, broadcast_id: int):
    try:
        broadcast = Broadcast.objects.get(id=broadcast_id)
    except Broadcast.DoesNotExist:
        return JsonResponse({"detail": "Broadcast not found."}, status=404)

    broadcast.status = Broadcast.BroadcastStatus.SENT
    broadcast.save()

    return JsonResponse({"ok": True})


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

