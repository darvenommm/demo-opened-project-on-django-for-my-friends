import shutil
from datetime import datetime, timedelta
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from openpyxl import load_workbook

from core.models import (
    Category,
    Manufacturer,
    Order,
    OrderItem,
    PickupPoint,
    Product,
    Role,
    Supplier,
    User,
)

DATA_DIR = Path(settings.BASE_DIR) / "import_data"


def rows(filename: str):
    ws = load_workbook(DATA_DIR / filename, data_only=True).active

    for row in ws.iter_rows(min_row=2, values_only=True):
        if row and any(c is not None for c in row):
            yield row


def parse_date(value):
    return (datetime(1899, 12, 30) + timedelta(days=int(value))).date()


class Command(BaseCommand):
    help = "Импорт товаров, пользователей, заказов и пунктов выдачи из XLSX"

    @transaction.atomic
    def handle(self, *args, **kwargs):
        self.import_pickup_points()
        self.import_products()
        self.import_users()
        self.import_orders()
        self.stdout.write(self.style.SUCCESS("Импорт завершён."))

    def import_pickup_points(self):
        for (address,) in rows("suppliers.xlsx"):
            PickupPoint.objects.get_or_create(address=str(address).strip())
        self.stdout.write(f"Пунктов выдачи: {PickupPoint.objects.count()}")

    def import_products(self):
        media_products = Path(settings.MEDIA_ROOT) / "products"
        media_products.mkdir(parents=True, exist_ok=True)

        for row in rows("products.xlsx"):
            (
                article,
                name,
                unit,
                price,
                supplier_name,
                manufacturer_name,
                category_name,
                discount,
                quantity,
                description,
                photo,
            ) = row

            supplier, _ = Supplier.objects.get_or_create(name=str(supplier_name).strip())
            category, _ = Category.objects.get_or_create(name=str(category_name).strip())
            manufacturer, _ = Manufacturer.objects.get_or_create(
                name=str(manufacturer_name).strip(),
            )

            product, _ = Product.objects.update_or_create(
                article=str(article).strip(),
                defaults={
                    "name": name,
                    "category": category,
                    "description": description,
                    "manufacturer": manufacturer,
                    "supplier": supplier,
                    "price": price,
                    "unit": unit,
                    "quantity": quantity,
                    "discount": discount,
                },
            )

            if photo:
                src = DATA_DIR / str(photo).strip()

                if src.exists():
                    shutil.copy(src, media_products / src.name)
                    product.photo.name = f"products/{src.name}"
                    product.save(update_fields=["photo"])

        self.stdout.write(f"Товаров: {Product.objects.count()}")

    def import_users(self):
        for row in rows("users.xlsx"):
            role_name, fio, login, password = row

            role, _ = Role.objects.get_or_create(name=str(role_name).strip())

            if not User.objects.filter(username=str(login).strip()).exists():
                user = User(username=str(login).strip(), full_name=str(fio).strip(), role=role)
                user.set_password(str(password).strip())
                user.save()

        self.stdout.write(f"Пользователей: {User.objects.count()}")

    def import_orders(self):
        for row in rows("orders.xlsx"):
            (
                number,
                items_str,
                order_date,
                delivery_date,
                pickup_point_address,
                client_name,
                receive_code,
                status,
                *_,
            ) = row

            pickup_point, _ = PickupPoint.objects.get_or_create(
                address=str(pickup_point_address).strip(),
            )

            order, created = Order.objects.get_or_create(
                id=int(number),
                defaults={
                    "order_date": parse_date(order_date),
                    "delivery_date": parse_date(delivery_date),
                    "status": str(status).strip(),
                    "receive_code": str(receive_code).strip(),
                    "client_name": str(client_name).strip(),
                    "pickup_point": pickup_point,
                },
            )

            if created:
                parts = [p.strip() for p in str(items_str).split(", ") if p.strip()]

                for i in range(0, len(parts) - 1, 2):
                    article, count = parts[i], int(parts[i + 1])

                    try:
                        product = Product.objects.get(article=article)
                    except Product.DoesNotExist:
                        continue

                    OrderItem.objects.create(order=order, product=product, count=count)

        self.stdout.write(f"Заказов: {Order.objects.count()}, позиций: {OrderItem.objects.count()}")
