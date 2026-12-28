
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from apps.catalog.models import Product, ProductVariant

from .models import (
    StockLevel,
    StockMovement,
    StockReservation,
    StockTransfer,
    StockTransferLine,
    Supplier,
    SupplierProduct,
    Warehouse,
)
from .services import (
    adjust_stock,
    consume_reservation,
    dispatch_transfer,
    expire_reservations,
    receive_stock,
    receive_transfer,
    release_reservation,
    reserve_stock,
)


class InventoryTestCase(TestCase):
    def setUp(self):
        self.product = Product.objects.create(
            name="Inventory Test Phone",
            slug="inventory-test-phone",
            price_rial=100000000,
        )

        self.warehouse = Warehouse.objects.create(
            name="Main Warehouse",
            code="main",
        )

        self.second_warehouse = Warehouse.objects.create(
            name="Secondary Warehouse",
            code="secondary",
        )

        self.stock = StockLevel.objects.create(
            warehouse=self.warehouse,
            product=self.product,
            on_hand=20,
            low_stock_threshold=5,
        )

        self.destination_stock = StockLevel.objects.create(
            warehouse=self.second_warehouse,
            product=self.product,
            on_hand=0,
        )


class StockLevelTests(InventoryTestCase):
    def test_available_quantity(self):
        self.assertEqual(self.stock.available_quantity, 20)

    def test_low_stock_detection(self):
        adjust_stock(
            stock_level=self.stock,
            delta=-16,
            notes="Test adjustment",
        )

        self.stock.refresh_from_db()

        self.assertEqual(self.stock.available_quantity, 4)
        self.assertTrue(self.stock.is_low_stock)

    def test_stock_requires_exactly_one_target(self):
        invalid_stock = StockLevel(
            warehouse=self.warehouse,
            on_hand=10,
        )

        with self.assertRaises(ValidationError):
            invalid_stock.full_clean()

    def test_variant_stock(self):
        variant = ProductVariant.objects.create(
            product=self.product,
            name="Black version",
        )

        stock = StockLevel.objects.create(
            warehouse=self.warehouse,
            variant=variant,
            on_hand=8,
        )

        self.assertEqual(stock.tracked_product, self.product)


class StockAdjustmentTests(InventoryTestCase):
    def test_receive_stock(self):
        receive_stock(
            stock_level=self.stock,
            quantity=5,
            reference="PURCHASE-001",
        )

        self.stock.refresh_from_db()

        self.assertEqual(self.stock.on_hand, 25)

    def test_remove_stock(self):
        adjust_stock(
            stock_level=self.stock,
            delta=-5,
            notes="Damaged items",
        )

        self.stock.refresh_from_db()

        self.assertEqual(self.stock.on_hand, 15)

    def test_cannot_remove_reserved_stock(self):
        reserve_stock(
            stock_level=self.stock,
            quantity=10,
            reference="ORDER-001",
        )

        with self.assertRaises(ValidationError):
            adjust_stock(
                stock_level=self.stock,
                delta=-11,
                notes="Invalid removal",
            )

    def test_zero_adjustment_is_rejected(self):
        with self.assertRaises(ValidationError):
            adjust_stock(
                stock_level=self.stock,
                delta=0,
                notes="No change",
            )

    def test_adjustment_creates_movement(self):
        adjust_stock(
            stock_level=self.stock,
            delta=3,
            notes="Stock correction",
        )

        movement = StockMovement.objects.get(
            stock_level=self.stock,
        )

        self.assertEqual(movement.quantity_delta, 3)
        self.assertEqual(
            movement.movement_type,
            StockMovement.MovementType.ADJUSTMENT,
        )


class StockReservationTests(InventoryTestCase):
    def test_reserve_stock(self):
        reservation = reserve_stock(
            stock_level=self.stock,
            quantity=5,
            reference="ORDER-100",
        )

        self.stock.refresh_from_db()

        self.assertEqual(self.stock.on_hand, 20)
        self.assertEqual(self.stock.reserved_quantity, 5)
        self.assertEqual(self.stock.available_quantity, 15)
        self.assertEqual(
            reservation.status,
            StockReservation.Status.ACTIVE,
        )

    def test_cannot_reserve_more_than_available(self):
        with self.assertRaises(ValidationError):
            reserve_stock(
                stock_level=self.stock,
                quantity=25,
                reference="ORDER-101",
            )

    def test_release_reservation(self):
        reservation = reserve_stock(
            stock_level=self.stock,
            quantity=5,
            reference="ORDER-102",
        )

        release_reservation(reservation=reservation)

        self.stock.refresh_from_db()
        reservation.refresh_from_db()

        self.assertEqual(self.stock.reserved_quantity, 0)
        self.assertEqual(
            reservation.status,
            StockReservation.Status.RELEASED,
        )

    def test_consuming_reservation_reduces_stock(self):
        reservation = reserve_stock(
            stock_level=self.stock,
            quantity=4,
            reference="ORDER-103",
        )

        consume_reservation(reservation=reservation)

        self.stock.refresh_from_db()
        reservation.refresh_from_db()

        self.assertEqual(self.stock.on_hand, 16)
        self.assertEqual(self.stock.reserved_quantity, 0)
        self.assertEqual(
            reservation.status,
            StockReservation.Status.CONSUMED,
        )

    def test_reservation_cannot_be_consumed_twice(self):
        reservation = reserve_stock(
            stock_level=self.stock,
            quantity=3,
            reference="ORDER-104",
        )

        consume_reservation(reservation=reservation)

        with self.assertRaises(ValidationError):
            consume_reservation(reservation=reservation)

    def test_reservation_expiration(self):
        reservation = reserve_stock(
            stock_level=self.stock,
            quantity=3,
            reference="ORDER-105",
            expires_at=timezone.now() + timedelta(minutes=5),
        )

        reservation.expires_at = timezone.now() - timedelta(minutes=1)
        reservation.save(update_fields=["expires_at", "updated_at"])

        count = expire_reservations()

        reservation.refresh_from_db()
        self.stock.refresh_from_db()

        self.assertEqual(count, 1)
        self.assertEqual(
            reservation.status,
            StockReservation.Status.RELEASED,
        )
        self.assertEqual(self.stock.reserved_quantity, 0)


class WarehouseTransferTests(InventoryTestCase):
    def create_transfer(self):
        transfer = StockTransfer.objects.create(
            reference="TRANSFER-001",
            source_warehouse=self.warehouse,
            destination_warehouse=self.second_warehouse,
        )

        StockTransferLine.objects.create(
            transfer=transfer,
            source_stock=self.stock,
            destination_stock=self.destination_stock,
            quantity=5,
        )

        return transfer

    def test_dispatch_transfer(self):
        transfer = self.create_transfer()

        dispatch_transfer(transfer=transfer)

        self.stock.refresh_from_db()
        self.destination_stock.refresh_from_db()
        transfer.refresh_from_db()

        self.assertEqual(self.stock.on_hand, 15)
        self.assertEqual(self.destination_stock.on_hand, 0)
        self.assertEqual(
            transfer.status,
            StockTransfer.Status.IN_TRANSIT,
        )

    def test_receive_transfer(self):
        transfer = self.create_transfer()

        dispatch_transfer(transfer=transfer)
        receive_transfer(transfer=transfer)

        self.stock.refresh_from_db()
        self.destination_stock.refresh_from_db()
        transfer.refresh_from_db()

        self.assertEqual(self.stock.on_hand, 15)
        self.assertEqual(self.destination_stock.on_hand, 5)
        self.assertEqual(
            transfer.status,
            StockTransfer.Status.RECEIVED,
        )

    def test_transfer_cannot_be_dispatched_twice(self):
        transfer = self.create_transfer()

        dispatch_transfer(transfer=transfer)

        with self.assertRaises(ValidationError):
            dispatch_transfer(transfer=transfer)

    def test_transfer_requires_sufficient_stock(self):
        transfer = StockTransfer.objects.create(
            reference="TRANSFER-002",
            source_warehouse=self.warehouse,
            destination_warehouse=self.second_warehouse,
        )

        StockTransferLine.objects.create(
            transfer=transfer,
            source_stock=self.stock,
            destination_stock=self.destination_stock,
            quantity=100,
        )

        with self.assertRaises(ValidationError):
            dispatch_transfer(transfer=transfer)

        self.stock.refresh_from_db()
        transfer.refresh_from_db()

        # The atomic transaction must roll back completely.
        self.assertEqual(self.stock.on_hand, 20)
        self.assertEqual(
            transfer.status,
            StockTransfer.Status.DRAFT,
        )


class SupplierTests(InventoryTestCase):
    def test_supplier_creation(self):
        supplier = Supplier.objects.create(
            name="Example Supplier",
            code="example-supplier",
            phone="09120000000",
        )

        self.assertEqual(supplier.name, "Example Supplier")

    def test_supplier_product_relationship(self):
        supplier = Supplier.objects.create(
            name="Example Supplier",
            code="example-supplier-2",
        )

        supplied_product = SupplierProduct.objects.create(
            supplier=supplier,
            product=self.product,
            supplier_sku="SUP-100",
            purchase_price_rial=80000000,
        )

        self.assertEqual(supplied_product.product, self.product)
