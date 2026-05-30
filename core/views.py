from django.contrib.auth.mixins import UserPassesTestMixin
from django.contrib.auth.views import LoginView
from django.views.generic import ListView

from .models import Product, Supplier


class StaffRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        u = self.request.user
        return u.is_authenticated and (u.is_admin or u.is_manager)


class AdminRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        u = self.request.user
        return u.is_authenticated and u.is_admin


class UserLoginView(LoginView):
    template_name = "core/login.html"
    redirect_authenticated_user = True


class ProductListView(ListView):
    model = Product
    template_name = "core/product_lsit.html"
    context_object_name = "products"

    def get_queryset(self):
        return Product.objects.select_related("supplier", "manufacturer", "category").all()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["suppliers"] = Supplier.objects.all()

        return context
