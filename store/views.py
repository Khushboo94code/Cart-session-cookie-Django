from django.core.signing import BadSignature
from django.http import JsonResponse
from django.shortcuts import get_object_or_404

from .models import Product

# request.session['cart'] = {'1': {'quantity': 2, 'price': '499.00'}}
# Keys and prices are strings: the session is stored as JSON.


def product_list(request):
    print(request.session.session_key)
    return JsonResponse(list(Product.objects.values('id', 'name', 'price')), safe=False)

def cart_detail(request):
   
    cart = request.session.get('cart', {})
    
    return JsonResponse({
        'session_key': request.session.session_key,   # what's in your cookie
        'cart': cart,                                 # what's in the DB
        'total_items': sum(i['quantity'] for i in cart.values()),
    })


def cart_add(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    cart = request.session.get('cart', {})
    pid = str(product_id)

    if pid in cart:
        cart[pid]['quantity'] += 1
    else:
        cart[pid] = {'quantity': 1, 'price': str(product.price)}

    # Assigning back marks the session dirty so Django saves it.
    # Editing cart[pid] alone would NOT be detected.
    request.session['cart'] = cart
    return JsonResponse(cart)


def cart_remove(request, product_id):
    cart = request.session.get('cart', {})
    cart.pop(str(product_id), None)
    request.session['cart'] = cart
    return JsonResponse(cart)


def cart_clear(request):
    request.session.pop('cart', None)
    return JsonResponse({})


# --- plain cookies, for contrast ---------------------------------------
# The session cookie carries only an id; the data sits in the DB.
# These carry the value itself, in the browser, where the user can edit it.


def cookie_set(request):
    theme = request.GET.get('theme', 'dark')

    # You can't return a cookie in the JSON — build the response, then set it.
    response = JsonResponse({'set': {'theme': theme, 'tier': 'pro'}})

    response.set_cookie(
        'theme', theme,
        max_age=60 * 60 * 24 * 30,   # 30 days; omit and it dies on browser close
        samesite='Lax',
        # httponly=True,             # would hide it from document.cookie
        # secure=True,               # HTTPS only — breaks on local http
    )

    # Signed: still readable, but Django can tell if you edit it.
    response.set_signed_cookie('tier', 'pro', max_age=60 * 60 * 24 * 30, samesite='Lax')
    return response


def cookie_detail(request):
    # No default, so a tampered value raises instead of quietly falling back.
    try:
        tier = request.get_signed_cookie('tier')
    except BadSignature:
        tier = 'TAMPERED — signature does not match'
    except KeyError:
        tier = 'free'

    return JsonResponse({
        'theme': request.COOKIES.get('theme', 'light'),   # trusted blindly
        'tier': tier,                                     # tamper-evident
        'all_cookies': request.COOKIES,                   # everything the browser sent
    })


def cookie_clear(request):
    response = JsonResponse({})
    response.delete_cookie('theme')
    response.delete_cookie('tier')
    return response
