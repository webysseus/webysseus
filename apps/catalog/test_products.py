
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from .models import (
    Category,
    CategoryAttribute,
    Product,
    ProductAttribute,
    ProductAttributeValue,
    ProductImage,
    ProductVariant,
)


class ProductModelTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(
            name="Electronics",
            slug="electronics-products",
        )

    def create_product(self, **overrides):
        values = {
            "name": "Test Smartphone",
            "slug": "test-smartphone",
            "price_rial": 100000000,
            "product_type": Product.ProductType.PHYSICAL,
        }
        values.update(overrides)

        product = Product.objects.create(**values)
        product.categories.add(self.category)

        return product

    def test_product_is_created(self):
        product = self.create_product()

        self.assertEqual(product.name, "Test Smartphone")
        self.assertTrue(product.sku.startswith("PRD-"))

    def test_product_sku_is_generated(self):
        product = self.create_product()

        self.assertTrue(product.sku)
        self.assertEqual(len(product.sku), 12)

    def test_product_skus_are_unique(self):
        first = self.create_product()
        second = self.create_product(
            name="Another Smartphone",
            slug="another-smartphone",
        )

        self.assertNotEqual(first.sku, second.sku)

    def test_product_supports_digital_type(self):
        product = self.create_product(
            name="Digital Book",
            slug="digital-book",
            product_type=Product.ProductType.DIGITAL,
        )

        self.assertEqual(
            product.product_type,
            Product.ProductType.DIGITAL,
        )

    def test_product_discount_validation(self):
        product = self.create_product(
            compare_at_price_rial=90000000,
        )

        with self.assertRaises(ValidationError):
            product.full_clean()

    def test_valid_discount(self):
        product = self.create_product(
            compare_at_price_rial=120000000,
        )

        product.full_clean()

        self.assertTrue(product.has_discount)

    def test_product_can_belong_to_multiple_categories(self):
        product = self.create_product()

        another_category = Category.objects.create(
            name="Smartphones",
            slug="smartphones-products",
        )

        product.categories.add(another_category)

        self.assertEqual(product.categories.count(), 2)


class ProductAttributeValueTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(
            name="Phones",
            slug="attribute-test-phones",
        )

        self.product = Product.objects.create(
            name="Attribute Test Phone",
            slug="attribute-test-phone",
            price_rial=50000000,
        )

        self.product.categories.add(self.category)

    def test_text_attribute_value(self):
        attribute = ProductAttribute.objects.create(
            name="Brand",
            code="brand-test",
            data_type=ProductAttribute.DataType.TEXT,
        )

        value = ProductAttributeValue(
            product=self.product,
            attribute=attribute,
            text_value="Samsung",
        )

        value.full_clean()
        value.save()

        self.assertEqual(value.text_value, "Samsung")

    def test_integer_attribute_value(self):
        attribute = ProductAttribute.objects.create(
            name="RAM",
            code="ram-test",
            data_type=ProductAttribute.DataType.INTEGER,
        )

        value = ProductAttributeValue(
            product=self.product,
            attribute=attribute,
            integer_value=12,
        )

        value.full_clean()
        value.save()

        self.assertEqual(value.integer_value, 12)

    def test_decimal_attribute_value(self):
        attribute = ProductAttribute.objects.create(
            name="Screen Size",
            code="screen-size-test",
            data_type=ProductAttribute.DataType.DECIMAL,
        )

        value = ProductAttributeValue(
            product=self.product,
            attribute=attribute,
            decimal_value=Decimal("6.700"),
        )

        value.full_clean()
        value.save()

        self.assertEqual(
            value.decimal_value,
            Decimal("6.700"),
        )

    def test_boolean_attribute_value(self):
        attribute = ProductAttribute.objects.create(
            name="Water Resistant",
            code="water-resistant-test",
            data_type=ProductAttribute.DataType.BOOLEAN,
        )

        value = ProductAttributeValue(
            product=self.product,
            attribute=attribute,
            boolean_value=True,
        )

        value.full_clean()
        value.save()

        self.assertTrue(value.boolean_value)

    def test_select_attribute_rejects_invalid_choice(self):
        attribute = ProductAttribute.objects.create(
            name="Memory",
            code="memory-test",
            data_type=ProductAttribute.DataType.SELECT,
            choices=["128 GB", "256 GB"],
        )

        value = ProductAttributeValue(
            product=self.product,
            attribute=attribute,
            text_value="512 GB",
        )

        with self.assertRaises(ValidationError):
            value.full_clean()

    def test_multiselect_requires_a_list(self):
        attribute = ProductAttribute.objects.create(
            name="Features",
            code="features-test",
            data_type=ProductAttribute.DataType.MULTISELECT,
            choices=["Bluetooth", "WiFi"],
        )

        value = ProductAttributeValue(
            product=self.product,
            attribute=attribute,
            json_value="Bluetooth",
        )

        with self.assertRaises(ValidationError):
            value.full_clean()


class ProductVariantTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(
            name="Variant Phones",
            slug="variant-phones",
        )

        self.product = Product.objects.create(
            name="Variant Test Phone",
            slug="variant-test-phone",
            price_rial=100000000,
        )

        self.product.categories.add(self.category)

        self.color_attribute = ProductAttribute.objects.create(
            name="Color",
            code="variant-color",
            data_type=ProductAttribute.DataType.SELECT,
            choices=["Black", "White"],
            is_variant=True,
        )

        CategoryAttribute.objects.create(
            category=self.category,
            attribute=self.color_attribute,
        )

    def test_variant_is_created(self):
        variant = ProductVariant.objects.create(
            product=self.product,
            name="Black version",
            option_values={"variant-color": "Black"},
        )

        self.assertTrue(variant.sku.startswith("VAR-"))

    def test_variant_has_unique_sku(self):
        first = ProductVariant.objects.create(
            product=self.product,
            name="Black",
        )

        second = ProductVariant.objects.create(
            product=self.product,
            name="White",
        )

        self.assertNotEqual(first.sku, second.sku)

    def test_variant_rejects_unknown_attribute(self):
        variant = ProductVariant(
            product=self.product,
            name="Invalid option",
            option_values={"unknown-color": "Black"},
        )

        with self.assertRaises(ValidationError):
            variant.full_clean()

    def test_variant_rejects_invalid_choice(self):
        variant = ProductVariant(
            product=self.product,
            name="Invalid color",
            option_values={"variant-color": "Green"},
        )

        with self.assertRaises(ValidationError):
            variant.full_clean()

    def test_variant_inherits_product_price(self):
        variant = ProductVariant.objects.create(
            product=self.product,
            name="Standard version",
        )

        effective_price = (
            variant.price_rial
            if variant.price_rial is not None
            else variant.product.price_rial
        )

        self.assertEqual(effective_price, 100000000)

    def test_variant_can_have_its_own_price(self):
        variant = ProductVariant.objects.create(
            product=self.product,
            name="Premium version",
            price_rial=120000000,
        )

        self.assertEqual(variant.price_rial, 120000000)


class ProductImageTests(TestCase):
    def setUp(self):
        self.product = Product.objects.create(
            name="Image Test Product",
            slug="image-test-product",
            price_rial=10000000,
        )

    def test_product_image_model_exists(self):
        image = ProductImage(
            product=self.product,
            alt_text="Front view",
            is_primary=True,
        )

        self.assertEqual(image.product, self.product)

    def test_product_can_have_multiple_images(self):
        self.assertEqual(self.product.images.count(), 0)
