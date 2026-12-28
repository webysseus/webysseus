from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from apps.accounts.models import CustomerAddress
from apps.cart.models import Cart
from apps.catalog.models import Product
from apps.inventory.models import StockLevel
from apps.inventory.services import reserve_stock

from .models import Order, OrderItem

from apps.shipping.services import get_shipping_quote_for_address

from apps.notifications.services import notify_customer
from apps.notifications.models import Notification

from apps.promotions.models import Coupon

from apps.promotions.services import validate_coupon


ORDER_RESERVATION_MINUTES = 30


def _reserve_order_item(*, order, product, variant, quantity, user):
    """Reserve physical stock across active warehouses."""

    if product.product_type == Product.ProductType.DIGITAL:
        return

    stock_levels = StockLevel.objects.filter(
        warehouse__is_active=True,
    ).order_by("pk")

    if variant:
        stock_levels = stock_levels.filter(
            variant=variant,
            product__isnull=True,
        )
    else:
        stock_levels = stock_levels.filter(
            product=product,
            variant__isnull=True,
        )

    remaining = quantity

    for stock_level in stock_levels:
        available = stock_level.on_hand - stock_level.reserved_quantity

        if available <= 0:
            continue

        reserve_quantity = min(available, remaining)

        reserve_stock(
            stock_level=stock_level,
            quantity=reserve_quantity,
            reference=order.order_number,
            expires_at=order.expires_at,
            user=user,
        )

        remaining -= reserve_quantity

        if remaining == 0:
            break

    if remaining:
        raise ValidationError(
            f"موجودی محصول «{product.name}» برای ثبت سفارش کافی نیست."
        )


@transaction.atomic
def create_order(
    user,
    address,
    customer_notes="",
    shipping_rate_id=None,
    coupon_code=None,
):
    """Create an order, calculate shipping, and reserve physical inventory."""

    # Never trust a submitted address ID without checking ownership.
    address = CustomerAddress.objects.get(
        pk=address.pk,
        user=user,
    )

    cart = (
        Cart.objects.filter(user=user)
        .prefetch_related("items__product", "items__variant")
        .first()
    )

    if cart is None:
        raise ValidationError("سبد خرید شما خالی است.")

    cart_items = list(cart.items.all())

    if not cart_items:
        raise ValidationError("سبد خرید شما خالی است.")

    # Calculate the merchandise subtotal using current database prices.
    subtotal = 0

    for cart_item in cart_items:
        product = cart_item.product
        variant = cart_item.variant
        quantity = cart_item.quantity

        if product.status != Product.Status.PUBLISHED:
            raise ValidationError(
                f"محصول «{product.name}» دیگر قابل خرید نیست."
            )

        if variant and (
            variant.product_id != product.pk or not variant.is_active
        ):
            raise ValidationError(
                f"تنوع محصول «{product.name}» دیگر قابل خرید نیست."
            )

        active_variants_exist = product.variants.filter(
            is_active=True,
        ).exists()

        if active_variants_exist and variant is None:
            raise ValidationError(
                f"برای محصول «{product.name}» باید تنوع انتخاب شود."
            )

        unit_price = (
            variant.price_rial
            if variant and variant.price_rial is not None
            else product.price_rial
        )

        subtotal += unit_price * quantity

    coupon = None
    discount = 0

    if coupon_code:
        normalized_code = coupon_code.strip().upper()
        
        coupon = Coupon.objects.select_for_update().filter(
            code=normalized_code
        ).first()

        if coupon is None:
            raise ValidationError("کد تخفیف واردشده معتبر نیست.")

        coupon, discount = validate_coupon(
            code=coupon.code,
            user=user,
            subtotal_rial=subtotal,
        )

    shipping_quote = get_shipping_quote_for_address(
        address=address,
        rate_id=shipping_rate_id,
        subtotal_rial=subtotal,
    )

    final_total = subtotal - discount + shipping_quote.cost_rial

    now = timezone.now()
    expires_at = now + timedelta(minutes=ORDER_RESERVATION_MINUTES)

    order = Order.objects.create(
        user=user,
        recipient_name=address.recipient_name,
        recipient_phone=address.recipient_phone,
        province=address.province,
        city=address.city,
        address_line=address.address_line,
        alley=address.alley,
        building_number=address.building_number,
        unit=address.unit,
        postal_code=address.postal_code,
        delivery_notes=address.additional_notes,
        customer_notes=customer_notes,
        expires_at=expires_at,

        # Shipping snapshot.
        shipping_cost_rial=shipping_quote.cost_rial,
        shipping_status="confirmed",
        shipping_method_name=shipping_quote.method_name,
        shipping_method_code=shipping_quote.method_code,
        shipping_estimated_min_days=shipping_quote.estimated_min_days,
        shipping_estimated_max_days=shipping_quote.estimated_max_days,

        coupon=coupon,
        coupon_code_snapshot=coupon.code if coupon else "",
        discount_rial=discount,

        total_rial=final_total,
    )

    # Reserve inventory and create order item snapshots.
    for cart_item in cart_items:
        product = cart_item.product
        variant = cart_item.variant
        quantity = cart_item.quantity

        unit_price = (
            variant.price_rial
            if variant and variant.price_rial is not None
            else product.price_rial
        )

        line_total = unit_price * quantity

        _reserve_order_item(
            order=order,
            product=product,
            variant=variant,
            quantity=quantity,
            user=user,
        )

        OrderItem.objects.create(
            order=order,
            product=product,
            variant=variant,
            product_name=product.name,
            product_sku=product.sku,
            variant_name=variant.name if variant else "",
            variant_sku=variant.sku if variant else "",
            unit_price_rial=unit_price,
            quantity=quantity,
            line_total_rial=line_total,
        )

    order.subtotal_rial = subtotal
    order.discount_rial = discount
    order.shipping_cost_rial = shipping_quote.cost_rial
    order.total_rial = final_total

    order.save(
        update_fields=[
            "subtotal_rial",
            "shipping_cost_rial",
            "total_rial",
            "updated_at",
            "discount_rial",
        ]
    )

    notify_customer(
        user=user,
        category=Notification.Category.ORDER,
        title="سفارش شما ثبت شد",
        message=(
            f"سفارش {order.order_number} با موفقیت ثبت شد. "
            "برای تکمیل خرید، پرداخت آن را انجام دهید."
        ),
        target_url=f"/orders/{order.order_number}/",
        idempotency_key=f"order-created-{order.pk}",
    )

    # Clear the cart only after all reservations and snapshots succeed.
    cart.items.all().delete()

    return order