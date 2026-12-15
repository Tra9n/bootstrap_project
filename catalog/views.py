from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, DeleteView, DetailView, ListView, TemplateView, UpdateView, View

from .forms import ProductForm
from .models import Category, Product
from .services import (
    CACHE_TIMEOUT,
    get_cache_version,
    get_products_by_category,
    get_published_products,
    invalidate_catalog_cache,
)


DELETE_PERMISSION = 'catalog.delete_product'
UNPUBLISH_PERMISSION = 'catalog.can_unpublish_product'


def is_product_owner(user, product):
    return user.is_authenticated and product.owner_id == user.pk


def can_delete_product(user, product):
    return is_product_owner(user, product) or user.has_perm(DELETE_PERMISSION)


def visible_products(queryset, user):
    if user.has_perm(DELETE_PERMISSION) or user.has_perm(UNPUBLISH_PERMISSION):
        return queryset
    visible = Q(is_published=True)
    if user.is_authenticated:
        visible |= Q(owner_id=user.pk)
    return queryset.filter(visible)


class ProductListMixin:
    def get_products(self, category=None):
        products = get_published_products(category)
        if self.request.user.is_authenticated:
            queryset = Product.objects.all() if category is None else get_products_by_category(category)
            drafts = visible_products(queryset.filter(is_published=False), self.request.user)
            products = products + list(drafts.select_related('category').order_by('pk'))
        return products


class HomeListView(ProductListMixin, ListView):
    model = Product
    template_name = 'catalog/home.html'
    context_object_name = 'products'

    def get_queryset(self):
        return self.get_products()

class ProductDetailView(LoginRequiredMixin, DetailView):
    model = Product
    template_name = 'catalog/product_detail.html'
    context_object_name = 'product'

    def get(self, request, *args, **kwargs):
        self.cache_version = None if transaction.get_connection().in_atomic_block else get_cache_version()
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        return visible_products(super().get_queryset(), self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context['can_edit_product'] = is_product_owner(user, self.object)
        context['can_delete_product'] = can_delete_product(user, self.object)
        context['can_unpublish_product'] = self.object.is_published and user.has_perm(UNPUBLISH_PERMISSION)
        context['catalog_cache_version'] = self.cache_version
        context['catalog_cache_timeout'] = CACHE_TIMEOUT if self.cache_version is not None else 0
        return context


class ProductCreateView(LoginRequiredMixin, CreateView):
    model = Product
    form_class = ProductForm

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('product_detail', args=[self.object.pk])


class ProductUpdateView(LoginRequiredMixin, UpdateView):
    model = Product
    form_class = ProductForm

    def get_object(self, queryset=None):
        if self.request.method == 'POST':
            queryset = (self.get_queryset() if queryset is None else queryset).select_for_update()
        product = super().get_object(queryset)
        if not is_product_owner(self.request.user, product):
            raise PermissionDenied
        return product

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)

    def get_success_url(self):
        return reverse('product_detail', args=[self.object.pk])


class ProductDeleteView(LoginRequiredMixin, DeleteView):
    model = Product
    success_url = reverse_lazy('home')

    def get_object(self, queryset=None):
        product = super().get_object(queryset)
        if not can_delete_product(self.request.user, product):
            raise PermissionDenied
        return product


class ProductUnpublishView(LoginRequiredMixin, PermissionRequiredMixin, View):
    permission_required = UNPUBLISH_PERMISSION
    http_method_names = ['post']

    def post(self, request, pk):
        product = get_object_or_404(Product, pk=pk)
        changed = Product.objects.filter(pk=product.pk, is_published=True).update(
            is_published=False,
            updated_at=timezone.now(),
        )
        if changed:
            invalidate_catalog_cache(using=product._state.db)
        return redirect('product_detail', pk=product.pk)

class ContactsTemplateView(TemplateView):
    template_name = 'catalog/contacts.html'

class CategoryTemplateView(LoginRequiredMixin, ListView):
    model = Category
    template_name = 'catalog/category_list.html'
    context_object_name = 'categories'
    ordering = 'name'


class CategoryProductsView(LoginRequiredMixin, ProductListMixin, ListView):
    template_name = 'catalog/category_products.html'
    context_object_name = 'products'

    def get_queryset(self):
        self.category = get_object_or_404(Category, pk=self.kwargs['pk'])
        return self.get_products(self.category)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['category'] = self.category
        return context

class CatalogTemplateView(LoginRequiredMixin, TemplateView):
    template_name = 'catalog/catalog.html'
