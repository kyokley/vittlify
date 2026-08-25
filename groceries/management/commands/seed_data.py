from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError

from groceries.models import Item
from groceries.models import Shopper
from groceries.models import ShoppingList
from groceries.models import ShoppingListCategory
from groceries.models import ShoppingListMember

DEFAULT_PASSWORD = 'wert66'


class Command(BaseCommand):
    help = 'Seed the database with dummy shoppers, shopping lists, and items.'

    def add_arguments(self, parser):
        parser.add_argument('--password',
                            default=DEFAULT_PASSWORD,
                            help='Password for the seeded demo accounts')

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError('seed_data creates accounts with known passwords '
                               'and refuses to run when DEBUG is false.')

        password = options['password']
        alice = self._get_or_create_shopper('alice', 'alice@example.com', password)
        bob = self._get_or_create_shopper('bob', 'bob@example.com', password)

        groceries_list = self._get_or_create_list('Groceries', alice)
        costco_list = self._get_or_create_list('Costco Run', alice)
        self._share_list(groceries_list, bob)

        produce = self._get_or_create_category('Produce', groceries_list)
        dairy = self._get_or_create_category('Dairy', groceries_list)
        bakery = self._get_or_create_category('Bakery', groceries_list)

        self._add_item(groceries_list, 'Bananas', category=produce)
        self._add_item(groceries_list, 'Whole Milk', category=dairy)
        self._add_item(groceries_list, 'Sourdough Bread',
                       category=bakery,
                       comments='From the in-store bakery')
        self._add_item(groceries_list, 'Coffee',
                       comments='Whole beans, medium roast')
        self._add_item(groceries_list, 'Eggs', done=True)
        self._add_item(groceries_list, 'Avocados',
                       category=produce,
                       comments='Only when on sale',
                       done=True)

        self._add_item(costco_list, 'Paper Towels')
        self._add_item(costco_list, 'Olive Oil')
        self._add_item(costco_list, 'Laundry Detergent')
        self._add_item(costco_list, 'Rotisserie Chicken', done=True)

        self.stdout.write(self.style.SUCCESS('Successfully seeded the database.'))
        self.stdout.write(f'Log in as alice or bob with password "{password}".')

    def _get_or_create_shopper(self, username, email, password):
        user, user_created = User.objects.get_or_create(username=username,
                                                        defaults={'email': email})
        if user_created:
            user.set_password(password)
            user.save()
            self.stdout.write(f'Created shopper "{username}"')

        shopper, _ = Shopper.objects.get_or_create(user=user)
        return shopper

    def _get_or_create_list(self, name, owner):
        shopping_list = (ShoppingList.objects
                         .filter(name__iexact=name, owner=owner)
                         .first())
        if shopping_list:
            return shopping_list

        shopping_list = ShoppingList.new(name=name, owner=owner)
        self.stdout.write(f'Created shopping list "{name}"')
        return shopping_list

    def _share_list(self, shopping_list, shopper):
        _, created = ShoppingListMember.objects.get_or_create(shopper=shopper,
                                                              shopping_list=shopping_list)
        if created:
            self.stdout.write(f'Shared "{shopping_list.name}" with "{shopper.username}"')

    def _get_or_create_category(self, name, shopping_list):
        return ShoppingListCategory.new(name=name, shopping_list=shopping_list)

    def _add_item(self, shopping_list, name, category=None, comments='', done=False):
        # Item.new only dedupes against undone items, so check for an
        # existing item (done or not) to keep this command idempotent.
        item = (Item.objects
                .filter(shopping_list=shopping_list)
                .filter(name__iexact=name.strip())
                .first())

        if not item:
            item = Item.new(name=name,
                            shopping_list=shopping_list,
                            comments=comments)
            self.stdout.write(f'Added item "{item.name}" to "{shopping_list.name}"')

        changed = False
        if comments and item.comments != comments:
            item.comments = comments
            changed = True
        if category and item.category != category:
            item.category = category
            changed = True
        if done and not item.done:
            item.done = True
            changed = True
        if changed:
            item.save()

        return item
