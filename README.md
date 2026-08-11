# Django sessions + cart — minimal demo

## The idea

HTTP is stateless — every request arrives with no memory of the last one.
So the server keeps your data and hands the browser a **ticket**.

```
1. GET /cart/add/1/  ────────────►  server saves {'1': {...}}
                                    generates key "texfjl7x..."
   ◄──── Set-Cookie: sessionid=texfjl7x...

2. GET /cart/
   Cookie: sessionid=texfjl7x... ─►  looks that key up in django_session
   ◄──── your cart                   decodes the data, returns it
```

**The cart is never in the browser.** The browser holds a random 32-char
string. The data sits in the `django_session` table, keyed by that string.

That's why clearing cookies loses your cart, and why incognito gets its own.

## Layout

`shop` = project (config), `store` = app (the feature).

```
shop/settings.py   INSTALLED_APPS += 'store'
shop/urls.py       → include('store.urls')
store/models.py    Product table
store/urls.py      routes
store/views.py     cart logic
```

## What's stored

```python
request.session['cart'] = {'1': {'quantity': 2, 'price': '449.00'}}
```

- Keys are **strings** — sessions serialise to JSON, and JSON keys are strings.
  `cart[1]` and `cart['1']` would become two separate lines.
- Price is a **string** — JSON can't hold a `Decimal`. Never use float for money.
- We store the price at add-time, not the live one, so a price change tomorrow
  doesn't alter what the customer already saw.

## The one gotcha

```python
request.session['cart']['1']['quantity'] += 1   # ❌ silently lost
```

Django saves the session only when it sees an **assignment** to it. Mutating a
nested dict doesn't trip that flag. Either reassign:

```python
request.session['cart'] = cart        # ✅ what views.py does
request.session.modified = True       # ✅ or say it explicitly
```

## Run

```bash
source venv/bin/activate
python manage.py runserver
```

| URL | does |
|---|---|
| `/` | list products |
| `/cart/add/1/` | add product 1 |
| `/cart/` | show cart + your session key |
| `/cart/remove/1/` | drop product 1 |
| `/cart/clear/` | empty the cart |

Everything returns JSON, so just click through in the browser.

## Try this

1. Hit `/cart/add/1/` twice — quantity goes to 2.
2. Hit `/cart/` — note the `session_key`.
3. DevTools → Application → Cookies → `sessionid`. Same string.
4. Open `/cart/` in incognito — empty cart, `session_key: null`. Different ticket.
5. Delete the cookie, reload — cart gone.
6. See it server-side:

```bash
python manage.py shell -c "
from django.contrib.sessions.models import Session
for s in Session.objects.all():
    print(s.session_key, s.get_decoded(), s.expire_date)"
```

`session_data` in that table is base64 + a signature — **encoded, not
encrypted**. The signature blocks tampering; it doesn't hide anything.

## Useful API

```python
request.session['cart']            # read (KeyError if missing)
request.session.get('cart', {})    # safe read
request.session['cart'] = {...}    # write (marks dirty)
request.session.modified = True    # force save after nested edit
request.session.session_key        # the cookie value
request.session.get_expiry_age()   # seconds left
request.session.set_expiry(60)     # expire in 60s
request.session.flush()            # wipe data + new key (logout)
request.session.cycle_key()        # keep data, new key (do on login)
```

## Settings worth poking

In `shop/settings.py`:

```python
SESSION_COOKIE_AGE = 1209600            # 2 weeks. Set to 60 and watch it expire.
SESSION_EXPIRE_AT_BROWSER_CLOSE = False # True = cart dies with the browser
SESSION_SAVE_EVERY_REQUEST = False      # True = sliding expiry window
SESSION_ENGINE = '...backends.db'       # or cache / cached_db / signed_cookies
```

## Next steps

- Add quantity via `?quantity=3` instead of always 1.
- Merge the session cart into a DB cart on login (that's what real shops do).
- Swap `SESSION_ENGINE` to `cache` and see the DB table stop filling up.
