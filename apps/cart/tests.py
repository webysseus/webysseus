from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.catalog.models import Product, ProductVariant
from apps.inventory.models import StockLevel, Warehouse

from .models import Cart, CartItem
from .services import get_available_quantity


User = get_user_model()


class CartTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="cart-customer",
            email="cart@example.com",
            password="TestPassword123!",
        )

        self.warehouse = Warehouse.objects.create(
            name="انبار اصلی",
            code="main-cart-test",
            is_active=True,
        )

        self.product = Product.objects.create(
            name="محصول آزمایشی",
            slug="cart-test-product",
            status=Product.Status.PUBLISHED,
            price_rial=1_000_000,
        )

        self.stock = StockLevel.objects.create(
            warehouse=self.warehouse,
            product=self.product,
            on_hand=10,
            reserved_quantity=2,
        )


    def test_available_stock_excludes_reserved_quantity(self):
        self.assertEqual(
            get_available_quantity(self.product),
            8,
        )

    def test_guest_can_add_product(self):
        response = self.client.post(
            reverse(
                "cart:add",
                kwargs={"product_id": self.product.pk},
            ),
            {
                "quantity": 2,
            },
        )

        self.assertRedirects(
            response,
            reverse("cart:detail"),
        )

        self.assertEqual(
            self.client.session["webysseus_cart"][
                f"p{self.product.pk}-0"
            ],
            2,
        )

    def test_guest_cannot_add_more_than_available_stock(self):
        self.client.post(
            reverse(
                "cart:add",
                kwargs={"product_id": self.product.pk},
            ),
            {
                "quantity": 9,
            },
        )

        self.assertNotIn(
            f"p{self.product.pk}-0",
            self.client.session.get("webysseus_cart", {}),
        )

    def test_authenticated_customer_gets_persistent_cart(self):
        self.client.force_login(self.user)

        self.client.post(
            reverse(
                "cart:add",
                kwargs={"product_id": self.product.pk},
            ),
            {
                "quantity": 3,
            },
        )

        cart = Cart.objects.get(user=self.user)

        item = CartItem.objects.get(
            cart=cart,
            product=self.product,
        )

        self.assertEqual(item.quantity, 3)

    def test_authenticated_customer_cannot_exceed_stock(self):
        self.client.force_login(self.user)

        self.client.post(
            reverse(
                "cart:add",
                kwargs={"product_id": self.product.pk},
            ),
            {
                "quantity": 9,
            },
        )

        self.assertFalse(
            CartItem.objects.filter(
                cart__user=self.user,
                product=self.product,
            ).exists()
        )

    def test_guest_cart_is_merged_after_login(self):
        self.client.post(
            reverse(
                "cart:add",
                kwargs={"product_id": self.product.pk},
            ),
            {
                "quantity": 2,
            },
        )

        self.client.force_login(self.user)

        item = CartItem.objects.get(
            cart__user=self.user,
            product=self.product,
        )

        self.assertEqual(item.quantity, 2)

        self.assertNotIn(
            "webysseus_cart",
            self.client.session,
        )

    def test_existing_cart_item_quantity_is_merged(self):
        self.client.force_login(self.user)

        self.client.post(
            reverse(
                "cart:add",
                kwargs={"product_id": self.product.pk},
            ),
            {
                "quantity": 2,
            },
        )

        self.client.logout()

        self.client.post(
            reverse(
                "cart:add",
                kwargs={"product_id": self.product.pk},
            ),
            {
                "quantity": 1,
            },
        )

        self.client.force_login(self.user)

        item = CartItem.objects.get(
            cart__user=self.user,
            product=self.product,
        )

        self.assertEqual(item.quantity, 3)

    def test_cart_page_loads(self):
        response = self.client.get(
            reverse("cart:detail")
        )

        self.assertEqual(response.status_code, 200)

    def test_product_price_is_calculated_on_server(self):
        self.client.force_login(self.user)

        self.client.post(
            reverse(
                "cart:add",
                kwargs={"product_id": self.product.pk},
            ),
            {
                "quantity": 2,
                "price": "1",
            },
        )

        item = CartItem.objects.get(
            cart__user=self.user,
            product=self.product,
        )

        self.assertEqual(
            item.line_total_rial,
            2_000_000,
        )

    def test_variant_requires_its_own_stock(self):
        variant = ProductVariant.objects.create(
            product=self.product,
            name="نسخه ویژه",
            price_rial=1_200_000,
            is_active=True,
        )

        response = self.client.post(
            reverse(
                "cart:add",
                kwargs={"product_id": self.product.pk},
            ),
            {
                "variant_id": variant.pk,
                "quantity": 1,
            },
        )

        self.assertEqual(response.status_code, 302)

        # The product's stock is not used as a substitute
        # for variant stock.
        self.assertFalse(
            CartItem.objects.filter(
                product=self.product,
                variant=variant,
            ).exists()
        )

    def test_variant_with_stock_can_be_added(self):
        variant = ProductVariant.objects.create(
            product=self.product,
            name="نسخه موجود",
            price_rial=1_200_000,
            is_active=True,
        )

        StockLevel.objects.create(
            warehouse=self.warehouse,
            variant=variant,
            on_hand=5,
            reserved_quantity=1,
        )

        self.client.force_login(self.user)

        self.client.post(
            reverse(
                "cart:add",
                kwargs={"product_id": self.product.pk},
            ),
            {
                "variant_id": variant.pk,
                "quantity": 2,
            },
        )

        self.assertTrue(
            CartItem.objects.filter(
                product=self.product,
                variant=variant,
                quantity=2,
            ).exists()
        )

    def test_digital_product_does_not_require_stock(self):
        digital_product = Product.objects.create(
            name="محصول دیجیتال",
            slug="cart-test-digital-product",
            product_type=Product.ProductType.DIGITAL,
            status=Product.Status.PUBLISHED,
            price_rial=500_000,
        )

        self.client.post(
            reverse(
                "cart:add",
                kwargs={"product_id": digital_product.pk},
            ),
            {
                "quantity": 2,
            },
        )

        self.assertIn(
            f"p{digital_product.pk}-0",
            self.client.session.get("webysseus_cart", {}),
        )

    def test_draft_product_cannot_be_added(self):
        draft = Product.objects.create(
            name="محصول پیش‌نویس",
            slug="cart-test-draft-product",
            status=Product.Status.DRAFT,
            price_rial=100_000,
        )

        response = self.client.post(
            reverse(
                "cart:add",
                kwargs={"product_id": draft.pk},
            ),
            {
                "quantity": 1,
            },
        )

        self.assertEqual(response.status_code, 404)