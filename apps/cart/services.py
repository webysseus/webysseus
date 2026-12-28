from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F, Sum

from apps.catalog.models import Product, ProductVariant
from apps.inventory.models import StockLevel

from .models import Cart, CartItem


SESSION_CART_KEY = "webysseus_cart"

MAX_ITEM_QUANTITY = 99


def get_available_quantity(product, variant=None):
    """
    Calculate available stock across all active warehouses.

    Digital products are not restricted by physical inventory.

    Returns:
        None: unlimited physical stock restriction (digital product).
        int: actual available quantity for a physical product.
    """

    if product.product_type == Product.ProductType.DIGITAL:
        return None

    stock_query = StockLevel.objects.filter(
        warehouse__is_active=True,
    )

    if variant:
        stock_query = stock_query.filter(
            variant=variant,
            product__isnull=True,
        )
    else:
        stock_query = stock_query.filter(
            product=product,
            variant__isnull=True,
        )

    totals = stock_query.aggregate(
        total_on_hand=Sum("on_hand"),
        total_reserved=Sum("reserved_quantity"),
    )

    on_hand = totals["total_on_hand"] or 0
    reserved = totals["total_reserved"] or 0

    return max(0, on_hand - reserved)


def validate_product_selection(product, variant=None):
    """Validate publication status and selected product variant."""

    if product.status != Product.Status.PUBLISHED:
        raise ValidationError("این محصول در حال حاضر قابل خرید نیست.")

    active_variants_exist = product.variants.filter(
        is_active=True,
    ).exists()

    if active_variants_exist and variant is None:
        raise ValidationError(
            "لطفاً ابتدا تنوع موردنظر محصول را انتخاب کنید."
        )

    if variant:
        if variant.product_id != product.pk:
            raise ValidationError("تنوع انتخاب‌شده معتبر نیست.")

        if not variant.is_active:
            raise ValidationError("این تنوع در حال حاضر فعال نیست.")

    return True


def validate_quantity(product, variant, quantity):
    """Check quantity limits and physical stock availability."""

    if quantity < 1:
        raise ValidationError("تعداد باید حداقل یک عدد باشد.")

    if quantity > MAX_ITEM_QUANTITY:
        raise ValidationError(
            f"حداکثر تعداد قابل خرید برای هر قلم "
            f"{MAX_ITEM_QUANTITY} عدد است."
        )

    available = get_available_quantity(product, variant)

    if available is not None and quantity > available:
        raise ValidationError(
            f"موجودی کافی نیست. تعداد موجود: {available}"
        )

    return available


def get_or_create_user_cart(user):
    """Return the persistent cart for an authenticated customer."""

    cart, _ = Cart.objects.get_or_create(user=user)
    return cart


@transaction.atomic
def add_to_user_cart(*, user, product, variant=None, quantity=1):
    """Add an item to a registered customer's persistent cart."""

    validate_product_selection(product, variant)

    cart = get_or_create_user_cart(user)

    lookup = {
        "cart": cart,
        "product": product,
        "variant": variant,
    }

    item = (
        CartItem.objects
        .select_for_update()
        .filter(**lookup)
        .first()
    )

    current_quantity = item.quantity if item else 0
    new_quantity = current_quantity + quantity

    validate_quantity(product, variant, new_quantity)

    if item:
        item.quantity = new_quantity
        item.save(update_fields=["quantity", "updated_at"])
    else:
        item = CartItem.objects.create(
            **lookup,
            quantity=quantity,
        )

    return item


def _get_session_cart(request):
    """Return a sanitized guest cart dictionary."""

    raw_cart = request.session.get(SESSION_CART_KEY, {})

    if not isinstance(raw_cart, dict):
        return {}

    clean_cart = {}

    for key, quantity in raw_cart.items():
        try:
            product_part, variant_part = key.split("-", 1)

            if not product_part.startswith("p"):
                continue

            product_id = int(product_part[1:])
            variant_id = int(variant_part)

            quantity = int(quantity)

            if product_id < 1 or variant_id < 0:
                continue

            if not 1 <= quantity <= MAX_ITEM_QUANTITY:
                continue

            clean_cart[key] = quantity

        except (ValueError, AttributeError):
            continue

    return clean_cart


def _session_item_key(product_id, variant_id=None):
    return f"p{product_id}-{variant_id or 0}"


def add_to_guest_cart(*, request, product, variant=None, quantity=1):
    """Add an item to a guest's session-based cart."""

    validate_product_selection(product, variant)

    cart = _get_session_cart(request)

    key = _session_item_key(
        product.pk,
        variant.pk if variant else None,
    )

    new_quantity = cart.get(key, 0) + quantity

    validate_quantity(product, variant, new_quantity)

    cart[key] = new_quantity

    request.session[SESSION_CART_KEY] = cart
    request.session.modified = True

    return cart


def add_to_cart(*, request, product, variant=None, quantity=1):
    """Choose persistent or session cart based on authentication."""

    if request.user.is_authenticated:
        return add_to_user_cart(
            user=request.user,
            product=product,
            variant=variant,
            quantity=quantity,
        )

    return add_to_guest_cart(
        request=request,
        product=product,
        variant=variant,
        quantity=quantity,
    )


def update_user_cart_item(*, user, item_id, quantity):
    """Change the quantity of one item in a customer's cart."""

    if quantity < 1:
        raise ValidationError("تعداد باید حداقل یک عدد باشد.")

    item = CartItem.objects.get(
        pk=item_id,
        cart__user=user,
    )

    validate_product_selection(item.product, item.variant)
    validate_quantity(item.product, item.variant, quantity)

    item.quantity = quantity
    item.save(update_fields=["quantity", "updated_at"])

    return item


def update_guest_cart_item(*, request, key, quantity):
    """Change the quantity of one item in a guest cart."""

    if quantity < 1:
        raise ValidationError("تعداد باید حداقل یک عدد باشد.")

    cart = _get_session_cart(request)

    if key not in cart:
        raise ValidationError("این قلم در سبد خرید وجود ندارد.")

    try:
        product_part, variant_part = key.split("-", 1)
        product_id = int(product_part[1:])
        variant_id = int(variant_part)
    except (ValueError, IndexError):
        raise ValidationError("شناسه قلم سبد خرید معتبر نیست.")

    product = Product.objects.filter(
        pk=product_id,
        status=Product.Status.PUBLISHED,
    ).first()

    if product is None:
        raise ValidationError("این محصول دیگر قابل خرید نیست.")

    variant = None

    if variant_id:
        variant = ProductVariant.objects.filter(
            pk=variant_id,
            product=product,
            is_active=True,
        ).first()

        if variant is None:
            raise ValidationError("تنوع این محصول دیگر قابل خرید نیست.")

    validate_product_selection(product, variant)
    validate_quantity(product, variant, quantity)

    cart[key] = quantity

    request.session[SESSION_CART_KEY] = cart
    request.session.modified = True

    return cart


def remove_user_cart_item(*, user, item_id):
    """Remove an item belonging to the current customer's cart."""

    deleted, _ = CartItem.objects.filter(
        pk=item_id,
        cart__user=user,
    ).delete()

    return deleted > 0


def remove_guest_cart_item(*, request, key):
    """Remove an item from a guest's session cart."""

    cart = _get_session_cart(request)

    if key not in cart:
        return False

    del cart[key]

    request.session[SESSION_CART_KEY] = cart
    request.session.modified = True

    return True


def get_cart_rows(request):
    """
    Return a common cart representation for both guest and
    authenticated customers.
    """

    rows = []

    if request.user.is_authenticated:
        cart = (
            Cart.objects
            .filter(user=request.user)
            .prefetch_related(
                "items__product",
                "items__variant",
            )
            .first()
        )

        if cart is None:
            return rows

        for item in cart.items.all():
            product = item.product
            variant = item.variant

            if product.status != Product.Status.PUBLISHED:
                continue

            available = get_available_quantity(product, variant)
            unit_price = item.unit_price_rial

            rows.append({
                "key": str(item.pk),
                "product": product,
                "variant": variant,
                "quantity": item.quantity,
                "unit_price_rial": unit_price,
                "line_total_rial": unit_price * item.quantity,
                "available_quantity": available,
            })

        return rows

    session_cart = _get_session_cart(request)

    for key, quantity in session_cart.items():
        product_part, variant_part = key.split("-", 1)

        product_id = int(product_part[1:])
        variant_id = int(variant_part)

        product = (
            Product.objects
            .filter(
                pk=product_id,
                status=Product.Status.PUBLISHED,
            )
            .first()
        )

        if product is None:
            continue

        variant = None

        if variant_id:
            variant = ProductVariant.objects.filter(
                pk=variant_id,
                product=product,
                is_active=True,
            ).first()

            if variant is None:
                continue

        unit_price = (
            variant.price_rial
            if variant and variant.price_rial is not None
            else product.price_rial
        )

        available = get_available_quantity(product, variant)

        rows.append({
            "key": key,
            "product": product,
            "variant": variant,
            "quantity": quantity,
            "unit_price_rial": unit_price,
            "line_total_rial": unit_price * quantity,
            "available_quantity": available,
        })

    return rows


def get_cart_summary(request):
    """Calculate cart count and subtotal."""

    rows = get_cart_rows(request)

    return {
        "cart_rows": rows,
        "cart_count": sum(row["quantity"] for row in rows),
        "cart_subtotal_rial": sum(
            row["line_total_rial"] for row in rows
        ),
    }


@transaction.atomic
def merge_guest_cart(*, request, user):
    """
    Merge guest session items into the customer's persistent cart.

    Invalid or unavailable items are skipped. The merge does not
    reserve stock and does not change warehouse inventory.
    """

    session_cart = _get_session_cart(request)

    for key, quantity in session_cart.items():
        product_part, variant_part = key.split("-", 1)

        product_id = int(product_part[1:])
        variant_id = int(variant_part)

        product = Product.objects.filter(
            pk=product_id,
            status=Product.Status.PUBLISHED,
        ).first()

        if product is None:
            continue

        variant = None

        if variant_id:
            variant = ProductVariant.objects.filter(
                pk=variant_id,
                product=product,
                is_active=True,
            ).first()

            if variant is None:
                continue

        try:
            add_to_user_cart(
                user=user,
                product=product,
                variant=variant,
                quantity=quantity,
            )
        except ValidationError:
            # Do not prevent login because an old cart item
            # is no longer available.
            continue

    request.session.pop(SESSION_CART_KEY, None)
    request.session.modified = True