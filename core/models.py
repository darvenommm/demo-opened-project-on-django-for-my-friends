from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse


class Role(models.Model):
    """Справочник ролей: admin, manager, client."""
    name = models.CharField("Роль", max_length=50, unique=True)

    class Meta:
        verbose_name = "Роль"
        verbose_name_plural = "Роли"
        ordering = ["name"]

    def __str__(self):
        return self.name


class User(AbstractUser):
    """Кастомный пользователь: ФИО + ссылка на роль."""
    full_name = models.CharField("ФИО", max_length=255, blank=True)
    role = models.ForeignKey(
        Role,
        verbose_name="Роль",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="users",
    )

    @property
    def is_admin(self):
        return bool(self.role and self.role.name == "admin")

    @property
    def is_manager(self):
        return bool(self.role and self.role.name == "manager")

    def __str__(self):
        return self.full_name or self.username


class Supplier(models.Model):
    """Справочник поставщиков."""
    name = models.CharField("Поставщик", max_length=200, unique=True)

    class Meta:
        verbose_name = "Поставщик"
        verbose_name_plural = "Поставщики"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Category(models.Model):
    """Справочник категорий"""
    name = models.CharField("Категория", max_length=200, unique=True)

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"
        ordering = ["name"]

    def __str__(self):
        return self.name

class Manufacturer(models.Model):
    """Справочник производителей."""
    name = models.CharField("Производитель", max_length=200, unique=True)

    class Meta:
        verbose_name = "Производитель"
        verbose_name_plural = "Производители"
        ordering = ["name"]

    def __str__(self):
        return self.name


class PickupPoint(models.Model):
    """Пункт выдачи заказов."""
    address = models.CharField("Адрес пункта выдачи", max_length=255, unique=True)

    class Meta:
        verbose_name = "Пункт выдачи"
        verbose_name_plural = "Пункты выдачи"
        ordering = ["address"]

    def __str__(self):
        return self.address


class Product(models.Model):
    """Товар в магазине."""
    article = models.CharField("Артикул", max_length=50, unique=True)
    name = models.CharField("Наименование", max_length=255)
    description = models.TextField("Описание", blank=True)
    unit = models.CharField("Ед. изм.", max_length=20, default="шт.")
    quantity = models.PositiveIntegerField("Количество на складе", default=0)
    photo = models.ImageField("Фотография", upload_to="products/", null=True, blank=True)
    is_editing = models.BooleanField(default=False, editable=False)
    price = models.DecimalField(
        "Цена",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    discount = models.DecimalField(
        "Скидка",
        max_digits=5,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    category = models.ForeignKey(
        Category,
        verbose_name="Категория",
        on_delete=models.PROTECT,
        related_name="products",
    )
    manufacturer = models.ForeignKey(
        Manufacturer,
        verbose_name="Производитель",
        on_delete=models.PROTECT,
        related_name="products"
    )
    supplier = models.ForeignKey(
        Supplier,
        verbose_name="Поставщик",
        on_delete=models.PROTECT,
        related_name="products"
    )

    @property
    def final_price(self):
        return round(self.price - self.price * self.discount / 100, 2)

    @property
    def has_discount(self):
        return bool(self.discount and self.discount > 0)

    def save(self, *args, **kwargs):
        if self.pk:
            try:
                old = Product.objects.get(pk=self.pk)
                if old.photo and old.photo != self.photo:
                    old.photo.delete(save=False)

            except Product.DoesNotExist:
                pass

        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("product_edit", kwargs={"pk": self.pk})

    class Meta:
        verbose_name = "Товар"
        verbose_name_plural = "Товары"
        ordering = ["name"]

    def __str__(self):
        return f"{self.article} - {self.name}"


class Order(models.Model):
    """Заказ в магазине."""

    class Status(models.TextChoices):
        NEW = ("Новый", "Новый")
        PACKING = ("В сборке", "В сборке")
        READY = ("Готов к выдаче", "Готов к выдаче")
        DONE = ("Завершён", "Завершён")
        CANCELLED = ("Отменён", "Отменён")

    order_date = models.DateField("Дата заказа")
    delivery_date = models.DateField("Дата выдачи", null=True, blank=True)
    client_name = models.CharField("ФИО клиента", max_length=255, blank=True)
    status = models.CharField("Статус", max_length=50, choices=Status, default=Status.NEW)
    receive_code = models.CharField("Код для получения", max_length=10, blank=True)
    pickup_point = models.ForeignKey(
        PickupPoint,
        verbose_name="Пункт выдачи",
        on_delete=models.PROTECT,
        related_name="orders",
    )
    user = models.ForeignKey(
        User,
        verbose_name="Клиент",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders"
    )

    def clean(self):
        if self.delivery_date and self.order_date and self.delivery_date < self.order_date:
            raise ValidationError("Дата выдачи не может быть раньше дат заказа.")

    class Meta:
        verbose_name = "Заказ"
        verbose_name_plural = "Заказы"
        ordering = ["-id"]

    def __str__(self):
        return f"Заказ: №{self.pk} ({self.status})"


class OrderItem(models.Model):
    """Позиция заказа: товара + количество."""
    count = models.PositiveIntegerField("Количество", default=1)
    order = models.ForeignKey(
        Order,
        verbose_name="Заказ",
        on_delete=models.CASCADE,
        related_name="items",
    )
    product = models.ForeignKey(
        Product,
        verbose_name="Товар",
        on_delete=models.PROTECT,
        related_name="order_items",
    )

    class Meta:
        verbose_name = "Позиция заказа"
        verbose_name_plural = "Позиции заказа"
        constraints = [
            models.UniqueConstraint(fields=["order", "product"], name="uniq_order_product"),
        ]

    def __str__(self):
        return f"{self.product.article} x {self.count}"
