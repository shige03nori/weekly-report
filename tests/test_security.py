import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

User = get_user_model()


@pytest.fixture
def admin(db):
    return User.objects.create_user(email='a@test.com', password='pass', name='管理者', is_admin=True)


@pytest.fixture
def admin2(db):
    return User.objects.create_user(email='b@test.com', password='pass', name='管理者2', is_admin=True)


@pytest.fixture
def member(db):
    return User.objects.create_user(email='m@test.com', password='pass', name='一般')


# --- 4. オープンリダイレクト ---
@pytest.mark.parametrize('next_url', ['https://evil.example/', '//evil.example/', 'javascript:alert(1)'])
def test_login_rejects_external_next(client, member, next_url):
    r = client.post(reverse('login') + '?next=' + next_url, {'username': 'm@test.com', 'password': 'pass'})
    assert r.status_code == 302
    assert r['Location'] == reverse('home')


def test_login_allows_internal_next(client, member):
    r = client.post(reverse('login') + '?next=/oneone/', {'username': 'm@test.com', 'password': 'pass'})
    assert r['Location'] == '/oneone/'


# --- 6. パスワード強度 ---
def test_create_user_rejects_weak_password(client, admin):
    client.force_login(admin)
    r = client.post(reverse('admin_users'), {'email': 'n@test.com', 'name': '新人', 'password': '1234'})
    assert r.status_code == 200
    assert not User.objects.filter(email='n@test.com').exists()


def test_create_user_accepts_strong_password(client, admin):
    client.force_login(admin)
    client.post(reverse('admin_users'), {'email': 'n@test.com', 'name': '新人', 'password': 'Xk9#mP2vLq7w'})
    assert User.objects.filter(email='n@test.com').exists()


# --- 7. 管理者の降格ガード ---
def test_cannot_demote_self(client, admin, admin2):
    client.force_login(admin)
    client.post(reverse('admin_toggle_admin', args=[admin.id]))
    admin.refresh_from_db()
    assert admin.is_admin


def test_cannot_demote_last_admin(client, admin, member):
    # 管理者が1人だけ → 別の管理者がいないので外せない（自分自身でも同じ）
    client.force_login(admin)
    client.post(reverse('admin_toggle_admin', args=[admin.id]))
    admin.refresh_from_db()
    assert admin.is_admin


def test_can_demote_other_admin(client, admin, admin2):
    client.force_login(admin)
    client.post(reverse('admin_toggle_admin', args=[admin2.id]))
    admin2.refresh_from_db()
    assert not admin2.is_admin


def test_edit_cannot_demote_self(client, admin, admin2):
    client.force_login(admin)
    client.post(reverse('admin_edit_user', args=[admin.id]),
                {'email': admin.email, 'name': admin.name, 'department': ''})
    admin.refresh_from_db()
    assert admin.is_admin


# --- 8. 標準管理画面は既定で非公開 ---
def test_django_admin_disabled_by_default(client):
    assert client.get('/admin/login/').status_code == 404


# --- 9. 不正な値は 500 でなく 404 ---
def test_invalid_week_returns_404(client, member):
    client.force_login(member)
    assert client.get('/report/not-a-date/').status_code == 404


def test_admin_unknown_user_returns_404(client, admin):
    client.force_login(admin)
    assert client.get(reverse('admin_report', args=[9999, '2026-01-05'])).status_code == 404
    assert client.post(reverse('admin_edit_user', args=[9999])).status_code == 404
    assert client.get(reverse('admin_status') + '?week=abc').status_code == 404


def test_edit_can_demote_other_admin(client, admin, admin2):
    client.force_login(admin)
    client.post(reverse('admin_edit_user', args=[admin2.id]),
                {'email': admin2.email, 'name': admin2.name, 'department': ''})
    admin2.refresh_from_db()
    assert not admin2.is_admin
