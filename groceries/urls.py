from django.urls import path, re_path
from . import (views,
               api_views,
               )

app_name = 'groceries'
urlpatterns = [
    path('', views.home, name='home'),
    path('signin/', views.signin, name='signin'),
    path('signout/', views.signout, name='signout'),
    path('settings/', views.settings, name='settings'),
    path('import_file/', views.import_file, name='import_file'),
    path('shopping_list_items/<int:pk>/', api_views.ShoppingListItemsView.as_view(), name='shopping_list_items'),
    path('item/<int:pk>/', api_views.ItemView.as_view()),
    path('item/', api_views.ItemView.as_view()),
    path('unsafe_item/', api_views.UnsafeItemView.as_view()),
    path('shopping_list/<int:pk>/', api_views.ShoppingListView.as_view(), name='shopping_list-detail'),
    path('shopping_list/', api_views.ShoppingListView.as_view()),
    path('shopper/<int:pk>/', api_views.ShopperView.as_view()),
    path('shopper/', api_views.ShopperView.as_view()),
    path('shared_lists/<int:shopper_id>/', views.shared_lists),
    path('shared_list_member/<int:shopper_id>/<int:list_id>/', views.shared_list_member_json),
    # kept as a regex so the token charset match stays exactly as before
    re_path(r'^socket/(?P<pk>[0-9a-z]+)/$', api_views.WebSocketTokenView.as_view(), name='socket'),
    path('category/', api_views.ShoppingListCategoryView.as_view()),
    path('sshkey/', api_views.SshKeyView.as_view()),
    path('sshkey/<int:pk>/', api_views.SshKeyView.as_view()),
    path('vt/', api_views.CliShoppingListItemsView.as_view()),
]
