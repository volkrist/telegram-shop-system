from django.urls import re_path

from . import views

# Optional trailing slash: Next.js proxy may call /api/foo without slash (Django APPEND_SLASH would 301-loop).
urlpatterns = [
    # catalog
    re_path(r"^categories/?$", views.get_categories),
    re_path(r"^products/?$", views.get_products),
    re_path(r"^products/(?P<product_id>\d+)/?$", views.get_product_detail),
    # cart
    re_path(r"^cart/(?P<telegram_id>\d+)/?$", views.get_cart),
    re_path(r"^cart/add/?$", views.add_to_cart),
    re_path(r"^cart/update/?$", views.update_cart_item),
    re_path(r"^cart/remove/?$", views.remove_from_cart),
    re_path(r"^cart/clear/?$", views.clear_cart),
    # orders
    re_path(r"^orders/create/?$", views.create_order),
    re_path(
        r"^orders/customer/(?P<telegram_id>\d+)/?$",
        views.list_customer_orders,
    ),
    re_path(
        r"^orders/(?P<order_id>\d+)/mark-paid/?$",
        views.order_mark_paid,
    ),
    re_path(
        r"^orders/(?P<order_id>\d+)/admin-status/?$",
        views.order_admin_set_status,
    ),
    re_path(r"^orders/admin/active/?$", views.admin_active_orders),
    re_path(r"^webapp/validate-init/?$", views.validate_webapp_init),
    # faq
    re_path(r"^faq/?$", views.get_faq),
    # settings
    re_path(r"^settings/?$", views.get_settings),
    re_path(r"^required-channels/?$", views.get_required_channels),
    # broadcasts
    re_path(r"^broadcasts/pending/?$", views.get_pending_broadcasts),
    re_path(
        r"^broadcasts/(?P<broadcast_id>\d+)/mark-sent/?$",
        views.mark_broadcast_sent,
    ),
    # customers
    re_path(r"^customers/upsert/?$", views.upsert_customer),
    re_path(r"^customers/?$", views.get_customers),
    re_path(r"^customers/(?P<telegram_id>\d+)/?$", views.get_customer),
    re_path(r"^update-logs/create/?$", views.create_update_log),
]
