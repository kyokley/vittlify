from django.shortcuts import render
from django.contrib.auth import (authenticate,
                                 login,
                                 logout,
                                 )
from django.contrib.auth.models import User
from django.http import (HttpResponseRedirect,
                         JsonResponse,
                         )
from .forms import SignInForm, ImportFileForm
from .models import (Shopper,
                     RecentlyCompletedShoppingList,
                     ShoppingList,
                     ShoppingListMember,
                     WebSocketToken,
                     )
from config.settings import EXTERNAL_NODE_SERVER


def home(request):
    context = {'loggedin': False}
    user = request.user
    if user and user.is_authenticated:
        context['loggedin'] = True
        shopper = Shopper.objects.filter(user=user).first()
        shopping_lists = list(shopper.shopping_lists.all())
        context['shopping_lists'] = shopping_lists
        recently_completed_list = RecentlyCompletedShoppingList(user)
        context['shopping_lists'].append(recently_completed_list)
        context['node_server'] = EXTERNAL_NODE_SERVER

        token = WebSocketToken()
        token.active = True
        token.shopper = shopper
        token.removeOldTokens(shopper)
        token.save()

        context['socket_token'] = token.guid
        context['theme'] = shopper.theme
    return render(request, 'groceries/home.html', context)


def settings(request):
    context = {'loggedin': False}
    user = request.user

    if not user or not user.is_authenticated:
        return HttpResponseRedirect('/vittlify')

    context['node_server'] = EXTERNAL_NODE_SERVER
    context['loggedin'] = True
    owner = Shopper.objects.filter(user=user).first()
    context['owner'] = owner
    context['theme'] = owner.theme
    owned_lists = list(Shopper.objects.filter(user=user)
                                      .first()
                                      .owned_lists
                                      .all())
    context['owned_lists'] = owned_lists
    context['shoppers'] = [shopper for shopper in Shopper.objects.select_related('user').all()
                           if shopper.user != user]
    context['sshkeys'] = list(owner.sshkey_set.all())
    return render(request, 'groceries/settings.html', context)


def signin(request):
    context = {}
    context['node_server'] = EXTERNAL_NODE_SERVER
    if request.method == 'POST':
        form = SignInForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']

            # Use a case insensitive search to find the right user
            user = User.objects.filter(username__iexact=username).first()

            if not user:
                raise Exception('Invalid User')

            # Django requires a call to authenticate. Pass along the
            # username as submitted; the auth backend performs the
            # case-insensitive match.
            user = authenticate(username=username, password=password)

            if user and user.is_active:
                login(request, user)
                context['loggedin'] = True
                context['user'] = request.user
            else:
                raise Exception('Invalid User')

            if user and 'next' in request.POST:
                return HttpResponseRedirect(request.POST['next'])
            return HttpResponseRedirect('/vittlify')
    else:
        form = SignInForm()

    context['form'] = form
    return render(request, 'groceries/signin.html', context)


def signout(request):
    logout(request)
    context = {}
    context['node_server'] = EXTERNAL_NODE_SERVER
    return render(request, 'groceries/signout.html', context)


def shared_lists(request, shopper_id):
    if request.method == 'GET':
        owner = Shopper.objects.filter(user=request.user).first()
        owned_lists = set(owner.owned_lists.all())

        shopper = Shopper.objects.get(pk=shopper_id)

        selected = set()

        for owned_list in owned_lists:
            if owned_list in shopper.shopping_lists.all():
                selected.add(owned_list)

        unselected = owned_lists.difference(selected)
        data = {'selected': [x.as_dict() for x in selected],
                'unselected': [x.as_dict() for x in unselected]}
        return JsonResponse(data)


def shared_list_member_json(request, shopper_id, list_id):
    owner = Shopper.objects.filter(user=request.user).first()
    shopping_list = ShoppingList.objects.get(pk=list_id)

    if owner != shopping_list.owner:
        raise ValueError('User is not the owner of the requested shopping list')

    shopper = Shopper.objects.get(pk=shopper_id)
    slm = (ShoppingListMember.objects
                             .filter(shopper=shopper)
                             .filter(shopping_list=shopping_list)
                             .first())

    if request.method == 'POST':
        if not slm:
            slm = ShoppingListMember.objects.create(**{'shopper': shopper,
                                                       'shopping_list': shopping_list})
            return JsonResponse(slm.as_dict(), status=201)
        else:
            return JsonResponse(slm.as_dict(), status=200)
    elif request.method == 'DELETE':
        if not slm:
            return JsonResponse({}, status=204)
        else:
            slm.delete()
            return JsonResponse({}, status=200)


def import_file(request):
    context = {'loggedin': False}
    user = request.user

    if not user or not user.is_authenticated:
        return HttpResponseRedirect('/vittlify')

    context = {'loggedin': True}
    shopper = Shopper.objects.filter(user=user).first()
    shopping_lists = list(shopper.shopping_lists.all())
    context['theme'] = shopper.theme
    context['shopping_lists'] = shopping_lists

    if request.method == 'POST':
        form = ImportFileForm(request.POST,
                              request.FILES,
                              shopper_id=shopper.id)
        if form.is_valid():
            form.generate_items_from_file()
            context['shopping_list'] = form.cleaned_data['shopping_list']
            return render(request, 'groceries/upload_success.html', context)
        else:
            context['form'] = form
            return render(request, 'groceries/upload_fail.html', context)

    return render(request, 'groceries/upload.html', context)
