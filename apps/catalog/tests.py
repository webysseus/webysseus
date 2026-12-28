from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from apps.catalog.models import (
    Category,
    CategoryAttribute,
    ProductAttribute,
)
from apps.catalog.services import get_effective_category_attributes


class CategoryModelTests(TestCase):

    def test_category_creation(self):
        category = Category.objects.create(
            name="Electronics",
            slug="electronics",
        )

        self.assertEqual(category.name, "Electronics")
        self.assertIsNone(category.parent)

    def test_category_hierarchy(self):
        parent = Category.objects.create(
            name="Electronics",
            slug="electronics",
        )

        child = Category.objects.create(
            name="Mobile Phones",
            slug="mobile-phones",
            parent=parent,
        )

        self.assertEqual(child.parent, parent)
        self.assertIn(child, parent.children.all())

    def test_category_cannot_create_circular_hierarchy(self):
        parent = Category.objects.create(
            name="Electronics",
            slug="electronics",
        )

        child = Category.objects.create(
            name="Mobile Phones",
            slug="mobile-phones",
            parent=parent,
        )

        parent.parent = child

        with self.assertRaises(ValidationError):
            parent.full_clean()

    def test_category_slug_is_unique(self):
        Category.objects.create(
            name="Electronics",
            slug="electronics",
        )

        duplicate = Category(
            name="Other Electronics",
            slug="electronics",
        )

        with self.assertRaises(ValidationError):
            duplicate.full_clean()


class ProductAttributeTests(TestCase):

    def test_text_attribute_creation(self):
        attribute = ProductAttribute.objects.create(
            name="Brand",
            code="brand",
            data_type=ProductAttribute.DataType.TEXT,
        )

        self.assertEqual(attribute.data_type, "text")

    def test_select_attribute_requires_choices(self):
        attribute = ProductAttribute(
            name="Color",
            code="color",
            data_type=ProductAttribute.DataType.SELECT,
            choices=[],
        )

        with self.assertRaises(ValidationError):
            attribute.full_clean()

    def test_select_attribute_accepts_valid_choices(self):
        attribute = ProductAttribute(
            name="Color",
            code="color",
            data_type=ProductAttribute.DataType.SELECT,
            choices=["Black", "White", "Blue"],
        )

        attribute.full_clean()

        self.assertTrue(attribute.has_choices)

    def test_duplicate_choices_are_rejected(self):
        attribute = ProductAttribute(
            name="Color",
            code="color",
            data_type=ProductAttribute.DataType.SELECT,
            choices=["Black", "Black"],
        )

        with self.assertRaises(ValidationError):
            attribute.full_clean()

    def test_text_attribute_does_not_accept_choices(self):
        attribute = ProductAttribute(
            name="Brand",
            code="brand",
            data_type=ProductAttribute.DataType.TEXT,
            choices=["Apple", "Samsung"],
        )

        with self.assertRaises(ValidationError):
            attribute.full_clean()


class CategoryAttributeTests(TestCase):

    def setUp(self):
        self.category = Category.objects.create(
            name="Mobile Phones",
            slug="mobile-phones",
        )

        self.attribute = ProductAttribute.objects.create(
            name="RAM",
            code="ram",
            data_type=ProductAttribute.DataType.INTEGER,
            unit="GB",
        )

    def test_attribute_can_be_assigned_to_category(self):
        assignment = CategoryAttribute.objects.create(
            category=self.category,
            attribute=self.attribute,
            is_required=True,
            is_filterable=True,
        )

        self.assertTrue(assignment.is_required)
        self.assertTrue(assignment.is_filterable)

    def test_same_attribute_cannot_be_assigned_twice(self):
        CategoryAttribute.objects.create(
            category=self.category,
            attribute=self.attribute,
        )

        with self.assertRaises(Exception):
            CategoryAttribute.objects.create(
                category=self.category,
                attribute=self.attribute,
            )

    def test_attribute_can_be_reused_in_multiple_categories(self):
        another_category = Category.objects.create(
            name="Laptops",
            slug="laptops",
        )

        CategoryAttribute.objects.create(
            category=self.category,
            attribute=self.attribute,
        )

        CategoryAttribute.objects.create(
            category=another_category,
            attribute=self.attribute,
        )

        self.assertEqual(
            self.attribute.category_assignments.count(),
            2,
        )

    def test_parent_attributes_are_inherited(self):
        parent = Category.objects.create(
            name="Electronics",
            slug="electronics",
        )

        child = Category.objects.create(
            name="Mobile Phones",
            slug="mobile-phones-inheritance",
            parent=parent,
        )

        attribute = ProductAttribute.objects.create(
            name="Brand",
            code="brand",
            data_type=ProductAttribute.DataType.TEXT,
        )

        CategoryAttribute.objects.create(
            category=parent,
            attribute=attribute,
            is_required=True,
        )

        effective = get_effective_category_attributes(child)

        self.assertEqual(len(effective), 1)
        self.assertEqual(effective[0].attribute, attribute)

    def test_child_configuration_overrides_parent(self):
        parent = Category.objects.create(
            name="Electronics",
            slug="electronics",
        )

        child = Category.objects.create(
            name="Mobile Phones",
            slug="mobile-phones-override",
            parent=parent,
        )

        attribute = ProductAttribute.objects.create(
            name="Brand",
            code="brand",
            data_type=ProductAttribute.DataType.TEXT,
        )

        CategoryAttribute.objects.create(
            category=parent,
            attribute=attribute,
            is_required=True,
        )

        CategoryAttribute.objects.create(
            category=child,
            attribute=attribute,
            is_required=False,
        )

        effective = get_effective_category_attributes(child)

        self.assertEqual(len(effective), 1)
        self.assertFalse(effective[0].is_required)


class CategoryViewTests(TestCase):

    def setUp(self):
        self.category = Category.objects.create(
            name="Electronics",
            slug="electronics",
            description="Electronic products",
        )

    def test_category_list_page(self):
        response = self.client.get(
            reverse("catalog:category_list")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Electronics")

    def test_category_detail_page(self):
        response = self.client.get(
            reverse(
                "catalog:category_detail",
                kwargs={"slug": "electronics"},
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Electronic products")

    def test_inactive_category_is_not_public(self):
        self.category.is_active = False
        self.category.save()

        response = self.client.get(
            reverse(
                "catalog:category_detail",
                kwargs={"slug": "electronics"},
            )
        )

        self.assertEqual(response.status_code, 404)