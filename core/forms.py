from django import forms

from .models import Order, Product


PHOTO_SIZE = (300, 200)


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            "photo",
            "name",
            "category",
            "description",
            "manufacturer",
            "supplier",
            "article",
            "price",
            "unit",
            "quantity",
            "discount",
        ]

    def clean_price(self):
        price = self.cleaned_data["price"]

        if price is None or price < 0:
            raise forms.ValidationError("Цена не может быть отрицательной.")

        return price

    def clean_discount(self):
        discount = self.cleaned_data["discount"]

        if discount < 0 or discount > 100:
            raise forms.ValidationError("Скидка должна быть в диапозоне 0-100%")

        return discount


class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ["status", "pickup_point", "order_date", "delivery_date", "client_name"]
        widgets = {
            "order_date": forms.DateInput(attrs={"type": "date"}),
            "delivery_date": forms.DateInput(attrs={"type": "date"}),
        }
