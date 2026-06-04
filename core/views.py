from django.contrib.auth.mixins import UserPassesTestMixin
from django.contrib.auth.views import LoginView
from django.views.generic import ListView, CreateView, UpdateView
from django.db.models import Q
from django.contrib import messages
from django.views import View
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from PIL import Image

from .models import Product, Supplier, OrderItem, Order
from .forms import ProductForm, OrderForm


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
    template_name = "core/product_list.html"
    context_object_name = "products"

    def _can_manage(self):
        u = self.request.user

        return u.is_authenticated and (u.is_admin or u.is_manager)

    def get_queryset(self):
        qs = Product.objects.select_related("supplier", "manufacturer", "category")

        if not self._can_manage():
            return qs

        search = self.request.GET.get("search", "").strip()
        if search:
            qs = qs.filter(
                Q(name__icontains=search)
                | Q(description__icontains=search)
                | Q(manufacturer__name__icontains=search)
                | Q(category__name__icontains=search)
            )

        supplier = self.request.GET.get("supplier", "all")
        if supplier and supplier != "all":
            qs = qs.filter(supplier_id=supplier)

        sort = self.request.GET.get("sort", "")
        match sort:
            case "asc":
                qs = qs.order_by("quantity")
            case "desc":
                qs = qs.order_by("-quantity")

        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["suppliers"] = Supplier.objects.all()
        context["can_manage"] = self._can_manage()
        context["current_search"] = self.request.GET.get("search", "")
        context["current_supplier"] = self.request.GET.get("supplier", "")
        context["current_sort"] = self.request.GET.get("sort", "")

        return context


PHOTO_SIZE = (300, 200)


def resize_photo(product: Product):
    if product.photo and product.photo.path:
        img = Image.open(product.photo.path)

        if img.size != PHOTO_SIZE:
            img = img.convert("RGB").resize(PHOTO_SIZE, Image.Resampling.LANCZOS)
            img.save(product.photo.path)


class ProductCreateView(AdminRequiredMixin, CreateView):
    model = Product
    form_class = ProductForm
    template_name = "core/product_form.html"
    success_url = reverse_lazy("product_list")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["is_edit"] = False

        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        resize_photo(self.object)
        messages.success(self.request, "Товар добавлен")

        return response


class ProductUpdateView(AdminRequiredMixin, UpdateView):
    model = Product
    form_class = ProductForm
    template_name = "core/product_form.html"
    success_url = reverse_lazy("product_list")

    def dispatch(self, request, *args, **kwargs):
        product = get_object_or_404(Product, pk=kwargs["pk"])
        if request.method == "GET" and product.is_editing:
            messages.warning(
                request,
                f"Товар «{product.name}» уже редактируется в другом окне. "
                "Закройте то окно или нажмите «Отмена» там.")
            return redirect("product_list")
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        self.object.is_editing = True
        self.object.save(update_fields=["is_editing"])
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["is_edit"] = True
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        resize_photo(self.object)
        self.object.is_editing = False
        self.object.save(update_fields=["is_editing"])
        messages.success(self.request, "Товар сохранён.")
        return response


class ProductEditCancelView(AdminRequiredMixin, View):
    """Снять блокировку редактирования (кнопка «Отмена»)."""
    def get(self, request, pk):
        product = get_object_or_404(Product, pk=pk)
        product.is_editing = False
        product.save(update_fields=["is_editing"])
        return redirect("product_list")


class ProductDeleteView(AdminRequiredMixin, View):
    """Удаление товара. Нельзя удалить товар, который есть в заказе."""
    def post(self, request, pk):
        product = get_object_or_404(Product, pk=pk)

        if OrderItem.objects.filter(product=product).exists():
            messages.error(
                request,
                f"Нельзя удалить товар «{product.name}»: он присутствует в заказах. "
                "Сначала удалите связанные позиции заказов.")
            return redirect("product_list")

        if product.photo:
            product.photo.delete(save=False)
        product.delete()

        messages.success(request, "Товар удалён.")
        return redirect("product_list")

class OrderListView(StaffRequiredMixin, ListView):
    model = Order
    template_name = "core/order_list.html"
    context_object_name = "orders"

    def get_queryset(self):
        return (Order.objects.select_related("pickup_point").prefetch_related("items__product").order_by("-id"))


class OrderCreateView(AdminRequiredMixin, CreateView):
    model = Order
    form_class = OrderForm
    template_name = "core/order_form.html"
    success_url = reverse_lazy("order_list")

    def form_valid(self, form):
        messages.success(self.request, "Заказ добавлен.")
        return super().form_valid(form)


class OrderUpdateView(AdminRequiredMixin, UpdateView):
    model = Order
    form_class = OrderForm
    template_name = "core/order_form.html"
    success_url = reverse_lazy("order_list")

    def form_valid(self, form):
        messages.success(self.request, "Заказ сохранён.")
        return super().form_valid(form)


class OrderDeleteView(AdminRequiredMixin, View):
    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        order.delete()
        messages.success(request, "Заказ удалён.")
        return redirect("order_list")
