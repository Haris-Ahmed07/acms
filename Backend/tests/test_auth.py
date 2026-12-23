"""Auth route tests. Firestore is faked in memory: nothing touches the real database."""

import os
import sys
from unittest.mock import MagicMock, patch

import pytest
from flask import Flask
from werkzeug.security import check_password_hash, generate_password_hash

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from routes import auth as auth_module  # noqa: E402
from utils.auth_tokens import verify_token  # noqa: E402


class FakeDoc:
    def __init__(self, store, doc_id):
        self._store = store
        self.reference = MagicMock()
        self.reference.update.side_effect = self._update
        self._id = doc_id

    def _update(self, changes):
        for key, value in changes.items():
            if value is auth_module.firestore.DELETE_FIELD:
                self._store[self._id].pop(key, None)
            else:
                self._store[self._id][key] = value

    def to_dict(self):
        return dict(self._store[self._id])


class FakeCollection:
    def __init__(self, store):
        self.store = store
        self._filter = None

    def where(self, field, _op, value):
        query = FakeCollection(self.store)
        query._filter = (field, value)
        return query

    def limit(self, _count):
        return self

    def stream(self):
        field, value = self._filter
        return [FakeDoc(self.store, i) for i, d in self.store.items() if d.get(field) == value]

    def add(self, data):
        self.store[f'doc{len(self.store)}'] = dict(data)


@pytest.fixture
def store():
    return {}


@pytest.fixture
def client(store):
    db = MagicMock()
    db.collection.return_value = FakeCollection(store)
    app = Flask(__name__)
    app.register_blueprint(auth_module.auth)
    auth_module._login_attempts.clear()
    with patch.object(auth_module, 'get_db', return_value=db):
        yield app.test_client()


VALID_SIGNUP = {'username': 'haris_01', 'email': 'Haris@Example.com', 'password': 'secret123'}


def test_signup_success_hashes_password(client, store):
    res = client.post('/auth/signup', json=VALID_SIGNUP)
    assert res.status_code == 201
    body = res.get_json()
    assert set(body) == {'userId', 'username', 'email', 'token'}
    assert verify_token(body['token']) == 'haris_01'
    assert body['email'] == 'haris@example.com'
    saved = next(iter(store.values()))
    assert 'password' not in saved
    assert saved['password_hash'] != 'secret123'
    assert check_password_hash(saved['password_hash'], 'secret123')


@pytest.mark.parametrize('change', [
    {'username': 'ab'},
    {'username': 'bad name!'},
    {'username': 'x' * 31},
    {'email': 'not-an-email'},
    {'password': 'short'},
    {'password': 12345678},
])
def test_signup_validation(client, store, change):
    res = client.post('/auth/signup', json={**VALID_SIGNUP, **change})
    assert res.status_code == 400
    assert not store


def test_signup_missing_body(client):
    assert client.post('/auth/signup', data='nope').status_code == 400


def test_signup_duplicate_username(client):
    assert client.post('/auth/signup', json=VALID_SIGNUP).status_code == 201
    res = client.post('/auth/signup', json={**VALID_SIGNUP, 'email': 'other@example.com'})
    assert res.status_code == 409


def test_signup_duplicate_email(client):
    assert client.post('/auth/signup', json=VALID_SIGNUP).status_code == 201
    res = client.post('/auth/signup', json={**VALID_SIGNUP, 'username': 'someone_else'})
    assert res.status_code == 409


def test_login_success(client, store):
    store['a'] = {'id': 'u1', 'username': 'haris', 'email': 'h@x.com',
                  'password_hash': generate_password_hash('secret123')}
    res = client.post('/auth/login', json={'username': 'haris', 'password': 'secret123'})
    assert res.status_code == 200
    body = res.get_json()
    token = body.pop('token')
    assert body == {'userId': 'u1', 'username': 'haris', 'email': 'h@x.com'}
    assert verify_token(token) == 'haris'


def test_login_wrong_password_and_unknown_user_are_identical(client, store):
    store['a'] = {'id': 'u1', 'username': 'haris', 'email': 'h@x.com',
                  'password_hash': generate_password_hash('secret123')}
    wrong = client.post('/auth/login', json={'username': 'haris', 'password': 'bad-password'})
    unknown = client.post('/auth/login', json={'username': 'ghost', 'password': 'secret123'})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.get_json() == unknown.get_json() == {'error': 'Invalid username or password'}


def test_login_bad_input(client):
    assert client.post('/auth/login', json={'username': 'haris'}).status_code == 400
    assert client.post('/auth/login', json={'username': 'haris', 'password': ''}).status_code == 400


def test_login_migrates_legacy_plaintext(client, store):
    store['a'] = {'id': 'u1', 'username': 'old', 'email': 'o@x.com', 'password': 'oldpass'}
    res = client.post('/auth/login', json={'username': 'old', 'password': 'oldpass'})
    assert res.status_code == 200
    assert 'password' not in store['a']
    assert check_password_hash(store['a']['password_hash'], 'oldpass')


def test_login_legacy_wrong_password_keeps_plaintext(client, store):
    store['a'] = {'id': 'u1', 'username': 'old', 'email': 'o@x.com', 'password': 'oldpass'}
    res = client.post('/auth/login', json={'username': 'old', 'password': 'nope-nope'})
    assert res.status_code == 401
    assert store['a']['password'] == 'oldpass'
    assert 'password_hash' not in store['a']


def test_login_rate_limit(client):
    payload = {'username': 'haris', 'password': 'whatever1'}
    for _ in range(auth_module.LOGIN_MAX_ATTEMPTS):
        assert client.post('/auth/login', json=payload).status_code == 401
    assert client.post('/auth/login', json=payload).status_code == 429
    # A different username is tracked separately.
    other = client.post('/auth/login', json={**payload, 'username': 'someone'})
    assert other.status_code == 401
