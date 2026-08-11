"""Session storage from scratch, in plain Python.

HTTP is stateless, so the server keeps the data and hands out a ticket.
This is just the storage half: a keyed store, expiry, and a dict-like
session object. No web framework involved.

Run:  python store/practise.py
"""

import json
import os
import time
import uuid

SESSION_FILE = os.path.join(os.path.dirname(__file__), 'sessions.json')
SESSION_COOKIE_AGE = 60 * 60 * 2  # 2 hours


class SessionStore:
    """Where sessions live. A dict keyed by session id, persisted as JSON."""

    def __init__(self, path=SESSION_FILE, max_age=SESSION_COOKIE_AGE):
        self.path = path
        self.max_age = max_age
        self._rows = self._read()
        self.clear_expired()

    # --- persistence ----------------------------------------------------
    def _read(self):
        try:
            with open(self.path) as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def _write(self):
        with open(self.path, 'w') as f:
            json.dump(self._rows, f, indent=2)

    # --- the API --------------------------------------------------------
    def create(self):
        """Mint a new session id and an empty row. Returns the id."""
        key = uuid.uuid4().hex
        self._rows[key] = {'data': {}, 'expires': time.time() + self.max_age}
        self._write()
        return key

    def load(self, key):
        """id -> data. None if the id is unknown or expired."""
        row = self._rows.get(key)
        if row is None:
            return None
        if row['expires'] < time.time():
            self.delete(key)
            return None
        return row['data']

    def save(self, key, data):
        self._rows[key] = {'data': data, 'expires': time.time() + self.max_age}
        self._write()

    def delete(self, key):
        self._rows.pop(key, None)
        self._write()

    def clear_expired(self):
        """Expired rows don't remove themselves — something has to sweep."""
        now = time.time()
        dead = [k for k, row in self._rows.items() if row['expires'] < now]
        for k in dead:
            del self._rows[k]
        if dead:
            self._write()
        return len(dead)


class Session:
    """One session: a dict that knows whether it was written to."""

    def __init__(self, store, key=None):
        self.store = store
        self.key = key
        self.data = store.load(key) if key else None
        self.modified = False
        if self.data is None:          # no id, or a stale/forged one
            self.key = store.create()
            self.data = {}

    def __getitem__(self, k):
        return self.data[k]

    def __setitem__(self, k, v):
        self.data[k] = v
        self.modified = True           # assignment is what trips the flag

    def __contains__(self, k):
        return k in self.data

    def get(self, k, default=None):
        return self.data.get(k, default)

    def pop(self, k, default=None):
        self.modified = True
        return self.data.pop(k, default)

    def expires_in(self):
        """Seconds left on this session."""
        return int(self.store._rows[self.key]['expires'] - time.time())

    def cycle_key(self):
        """Keep the data, swap the id. Do this on login."""
        data = self.data
        self.store.delete(self.key)
        self.key = self.store.create()
        self.data = data
        self.modified = True

    def flush(self):
        """Drop the data and the id. Logout."""
        self.store.delete(self.key)
        self.key = self.store.create()
        self.data = {}

    def save(self):
        """Only writes if something changed."""
        if self.modified:
            self.store.save(self.key, self.data)
            self.modified = False


if __name__ == '__main__':
    store = SessionStore()

    # First visit: no id, so one gets minted.
    s = Session(store)
    s['cart'] = {'1': {'quantity': 1, 'price': '499.00'}}
    s.save()
    key = s.key
    print('new   ', key[:8], s.data)

    # Later visit: hand back the id, get the same data.
    s = Session(store, key)
    print('reload', s.key[:8], s.data, f'({s.expires_in()}s left)')

    # The gotcha: mutating a nested dict doesn't mark the session dirty.
    s.data['cart']['1']['quantity'] = 99
    s.save()                                   # writes nothing
    print('nested', Session(store, key).data)  # still quantity 1

    cart = s.get('cart', {})
    cart['1']['quantity'] = 99
    s['cart'] = cart                           # assign back
    s.save()
    print('assign', Session(store, key).data)

    # An unknown id gets a fresh session, not an error.
    print('forged', Session(store, 'not-a-real-key').data)

    print('\nrows:', len(store._rows), '->', store.path)
