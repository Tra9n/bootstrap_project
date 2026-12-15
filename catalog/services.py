from uuid import uuid4

from django.core.cache import cache
from django.db import transaction

from .models import Product


CACHE_TIMEOUT = 300
VERSION_KEY = 'catalog:version'


def get_cache_version():
    return cache.get_or_set(VERSION_KEY, lambda: uuid4().hex, timeout=None)


def invalidate_catalog_cache(using=None):
    transaction.on_commit(lambda: cache.set(VERSION_KEY, uuid4().hex, timeout=None), using=using)


def get_products_by_category(category):
    return Product.objects.filter(category=category)


def get_published_products(category=None):
    queryset = Product.objects.all() if category is None else get_products_by_category(category)
    queryset = queryset.filter(is_published=True).select_related('category').order_by('pk')
    if transaction.get_connection(queryset.db).in_atomic_block:
        # A shared cache must not serve or store uncommitted product data.
        return list(queryset)
    scope = 'all' if category is None else category.pk
    key = f'catalog:published:{get_cache_version()}:{scope}'
    return cache.get_or_set(key, lambda: list(queryset), timeout=CACHE_TIMEOUT)
