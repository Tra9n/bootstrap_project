from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = 'Создаёт группу «Модератор продуктов» и назначает права на снятие с публикации и удаление.'

    @transaction.atomic
    def handle(self, *args, **options):
        codenames = {'can_unpublish_product', 'delete_product'}
        permissions = list(Permission.objects.filter(
            content_type__app_label='catalog',
            content_type__model='product',
            codename__in=codenames,
        ))
        if {permission.codename for permission in permissions} != codenames:
            raise CommandError('Права для продукта не найдены. Сначала выполните migrate.')

        group, _ = Group.objects.get_or_create(name='Модератор продуктов')
        group.permissions.add(*permissions)
        self.stdout.write(self.style.SUCCESS('Группа «Модератор продуктов» настроена.'))
