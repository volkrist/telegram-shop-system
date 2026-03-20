from django.urls import path

from . import views

urlpatterns = [
    # catalog
    path("categories/", views.get_categories),
    path("products/", views.get_products),
    path("products/<int:product_id>/", views.get_product_detail),
    # cart
    path("cart/<int:telegram_id>/", views.get_cart),
    path("cart/add/", views.add_to_cart),
    path("cart/update/", views.update_cart_item),
    path("cart/remove/", views.remove_from_cart),
    path("cart/clear/", views.clear_cart),
    # orders
    path("orders/create/", views.create_order),
    # faq
    path("faq/", views.get_faq),
    # settings
    path("settings/", views.get_settings),
    path("required-channels/", views.get_required_channels),
    # broadcasts
    path("broadcasts/pending/", views.get_pending_broadcasts),
    path("broadcasts/<int:broadcast_id>/mark-sent/", views.mark_broadcast_sent),
    # customers
    path("customers/upsert/", views.upsert_customer),
    path("customers/", views.get_customers),
    path("customers/<int:telegram_id>/", views.get_customer),
]

