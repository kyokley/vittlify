from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.urls import reverse

from groceries.management.commands.seed_data import DEFAULT_PASSWORD
from groceries.views import signin
from groceries.forms import ImportFileForm
from groceries.models import (ShoppingList,
                              Shopper,
                              Item,
                              ShoppingListCategory,
                              ShoppingListMember,
                              )

from rest_framework import status
from rest_framework.test import APITestCase
import mock

class TestSignIn(TestCase):
    def setUp(self):
        self.request = mock.MagicMock()
        self.request.method = 'POST'

        self.password = 'a_pass'
        self.new_username = 'some_user'

        self.form = mock.MagicMock()
        self.form.cleaned_data = {'username': self.new_username,
                                  'password': self.password}

        self.new_user = User()
        self.new_user.username = self.new_username
        self.new_user.set_password(self.password)
        self.new_user.save()

    @mock.patch('groceries.views.login')
    @mock.patch('groceries.views.authenticate')
    @mock.patch('groceries.views.SignInForm')
    def test_form_is_invalid(self,
                             mock_SignInForm,
                             mock_authenticate,
                             mock_login):
        self.form.is_valid.return_value = False
        mock_SignInForm.return_value = self.form

        signin(self.request)

        self.assertFalse(mock_authenticate.called)
        self.assertFalse(mock_login.called)

    @mock.patch('groceries.views.login')
    @mock.patch('groceries.views.authenticate')
    @mock.patch('groceries.views.SignInForm')
    def test_case_insensitive_username(self,
                                       mock_SignInForm,
                                       mock_authenticate,
                                       mock_login):
        self.form.is_valid.return_value = True
        self.form.cleaned_data = {'username': self.new_username.upper(),
                                  'password': self.password}

        mock_SignInForm.return_value = self.form

        signin(self.request)
        mock_authenticate.assert_called_once_with(username=self.new_username.upper(),
                                                  password=self.password)
        self.assertTrue(mock_login.called)

    @mock.patch('groceries.views.login')
    @mock.patch('groceries.views.authenticate')
    @mock.patch('groceries.views.SignInForm')
    def test_user_is_inactive(self,
                              mock_SignInForm,
                              mock_authenticate,
                              mock_login):
        authenticated_user = mock.MagicMock()
        authenticated_user.is_active = False

        mock_authenticate.return_value = authenticated_user

        self.form.is_valid.return_value = True
        self.form.cleaned_data = {'username': self.new_username.upper(),
                                  'password': self.password}

        mock_SignInForm.return_value = self.form

        self.assertRaisesMessage(Exception,
                                 'Invalid User',
                                 signin,
                                 self.request)
        mock_authenticate.assert_called_once_with(username=self.new_username.upper(),
                                                  password=self.password)
        self.assertFalse(mock_login.called)

    @mock.patch('groceries.views.login')
    @mock.patch('groceries.views.authenticate')
    @mock.patch('groceries.views.SignInForm')
    def test_user_does_not_exist(self,
                                 mock_SignInForm,
                                 mock_authenticate,
                                 mock_login):
        authenticated_user = mock.MagicMock()
        authenticated_user.is_active = False

        mock_authenticate.return_value = authenticated_user

        self.form.is_valid.return_value = True
        self.form.cleaned_data = {'username': 'some_test_user_that_does_not_exist',
                                  'password': self.password}

        mock_SignInForm.return_value = self.form

        self.assertRaisesMessage(Exception,
                                 'Invalid User',
                                 signin,
                                 self.request)
        self.assertFalse(mock_authenticate.called)
        self.assertFalse(mock_login.called)

class TestImportFile(TestCase):
    def setUp(self):
        self.form = ImportFileForm()
        self.shopping_list = mock.create_autospec(ShoppingList)
        self.form.cleaned_data = {'import_file': ('first',
                                                  'second',
                                                  'third',
                                                  'fourth'),
                                  'shopping_list': self.shopping_list}

    @mock.patch('groceries.forms.Item')
    def test_generate_items_from_file(self, mock_item):
        self.form.generate_items_from_file()

        mock_item.new.assert_any_call('first', self.shopping_list)
        mock_item.new.assert_any_call('second', self.shopping_list)
        mock_item.new.assert_any_call('third', self.shopping_list)
        mock_item.new.assert_any_call('fourth', self.shopping_list)
        self.assertEqual(mock_item.new.call_count, 4)

class TestShopperNew(TestCase):
    def setUp(self):
        self.test_user = User()
        self.test_user.username = 'test_user'
        self.test_user.email = 'test@user.com'
        self.test_user.save()

    def test_noUser_noUsername_noEmail(self):
        self.assertRaisesMessage(ValueError,
                                 'Either a user object or username and email must be provided',
                                 Shopper.new)

    def test_noUser_username_noEmail(self):
        self.assertRaisesMessage(ValueError,
                                 'Either a user object or username and email must be provided',
                                 Shopper.new,
                                 username='some_user')

    def test_noUser_noUsername_email(self):
        self.assertRaisesMessage(ValueError,
                                 'Either a user object or username and email must be provided',
                                 Shopper.new,
                                 email='test@user.com')

    def test_noUser_username_email(self):
        actual = Shopper.new(username='some_user',
                             email='test@user.com',
                             )
        self.assertEqual(actual.username, 'some_user')
        self.assertEqual(actual.email, 'test@user.com')
        self.assertEqual(actual.email_frequency, Shopper.WEEKLY)

    def test_user_noUsername_noEmail(self):
        actual = Shopper.new(user=self.test_user)
        self.assertEqual(actual.username, 'test_user')
        self.assertEqual(actual.email, 'test@user.com')
        self.assertEqual(actual.email_frequency, Shopper.WEEKLY)

class TestShoppingListItemsView(APITestCase):
    def setUp(self):
        self.test_shopper = Shopper.new(username='test_user',
                                        password='password',
                                        email='test@user.com')
        self.shopping_list = ShoppingList.new('test shopping list',
                                              self.test_shopper)
        self.item = Item.new('test item',
                             self.shopping_list)
        self.client.login(username='test_user', password='password')

    def test_(self):
        expected = {'done': False,
                    'name': u'Test Item',
                    'pk': self.item.id,
                    'shopping_list_id': self.shopping_list.id,
                    'category_id': None,
                    'comments': u'',
                    'guid': self.item.guid,
                    'category_name': None}
        # The view takes a shopping_list pk, not an item pk.
        response = self.client.get(reverse('groceries:shopping_list_items',
                                           args=[self.shopping_list.id]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(dict(response.data[0]), expected)

class TestItemNew(TestCase):
    def setUp(self):
        self.shopper = Shopper.new(username='item_tester',
                                   password='password',
                                   email='item_tester@test.com')
        self.shopping_list = ShoppingList.new('item test list',
                                              self.shopper)

    def test_new_creates_item(self):
        item = Item.new('apples', self.shopping_list)
        self.assertEqual('Apples', item.name)
        self.assertFalse(item.done)

    def test_new_dedupes_against_undone_items(self):
        first = Item.new('apples', self.shopping_list)
        second = Item.new('apples', self.shopping_list)
        self.assertEqual(first.id, second.id)

    def test_readding_done_item_recycles_existing_row(self):
        # The (name, shopping_list) unique constraint means a done item
        # must be recycled rather than inserted as a new row.
        first = Item.new('apples', self.shopping_list)
        first.done = True
        first.save()

        second = Item.new('apples', self.shopping_list)

        self.assertEqual(first.id, second.id)
        self.assertFalse(second.done)
        self.assertIsNone(second.date_completed)
        self.assertEqual(1, Item.objects.filter(shopping_list=self.shopping_list,
                                                name__iexact='apples').count())

    def test_readding_done_item_applies_new_comments(self):
        first = Item.new('apples', self.shopping_list, comments='granny smith')
        first.done = True
        first.save()

        second = Item.new('apples', self.shopping_list, comments='honeycrisp')

        self.assertEqual(first.id, second.id)
        self.assertEqual('honeycrisp', second.comments)

class TestShoppingListOwnerMembership(TestCase):
    def setUp(self):
        self.owner = Shopper.new(username='list_owner',
                                 password='password',
                                 email='list_owner@test.com')

    def _membership_count(self, shopping_list):
        return ShoppingListMember.objects.filter(shopper=self.owner,
                                                 shopping_list=shopping_list).count()

    def test_manager_create_creates_owner_membership(self):
        shopping_list = ShoppingList.objects.create(name='manager list',
                                                    owner=self.owner)
        self.assertEqual(1, self._membership_count(shopping_list))

    def test_new_creates_owner_membership(self):
        shopping_list = ShoppingList.new('new list', self.owner)
        self.assertEqual(1, self._membership_count(shopping_list))

    def test_direct_save_creates_owner_membership(self):
        shopping_list = ShoppingList(name='saved list', owner=self.owner)
        shopping_list.save()
        self.assertEqual(1, self._membership_count(shopping_list))

    @mock.patch('groceries.models.ShoppingListMember.objects.get_or_create')
    def test_failed_membership_creation_leaves_no_orphan_list(self, mock_get_or_create):
        # Patch get_or_create (not create): Manager.create/get_or_create are
        # QuerySet methods resolved via Manager.__getattr__, so patching
        # objects.create would be bypassed by QuerySet-internal calls.
        mock_get_or_create.side_effect = Exception('member creation failed')

        with self.assertRaises(Exception):
            ShoppingList.objects.create(name='orphan list', owner=self.owner)

        self.assertFalse(ShoppingList.objects.filter(name='orphan list').exists())

class TestSeedDataCommand(TestCase):
    @override_settings(DEBUG=True)
    def test_seed_is_idempotent(self):
        call_command('seed_data')
        call_command('seed_data')

        self.assertEqual(2, User.objects.filter(username__in=['alice', 'bob']).count())
        self.assertEqual(2, ShoppingList.objects.count())
        self.assertEqual(10, Item.objects.count())
        self.assertEqual(3, ShoppingListCategory.objects.count())
        self.assertEqual(3, ShoppingListMember.objects.count())

    @override_settings(DEBUG=True)
    def test_seed_sets_known_password(self):
        call_command('seed_data')

        alice = User.objects.get(username='alice')
        self.assertTrue(alice.check_password(DEFAULT_PASSWORD))

    @override_settings(DEBUG=False)
    def test_seed_refuses_to_run_when_debug_is_disabled(self):
        with self.assertRaises(CommandError):
            call_command('seed_data')
