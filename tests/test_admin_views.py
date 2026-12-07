import pytest
from datetime import date
from django.urls import reverse
from django.contrib.auth import get_user_model
from reports.models import WeeklyReport

User = get_user_model()


@pytest.fixture
def admin_user(db):
    return User.objects.create_user(
        email='admin@test.com', password='pass', name='管理者', is_admin=True
    )


@pytest.fixture
def regular_user(db):
    return User.objects.create_user(
        email='user@test.com', password='pass', name='一般ユーザー'
    )


def test_admin_status_requires_admin(client, regular_user):
    client.login(username='user@test.com', password='pass')
    response = client.get(reverse('admin_status'))
    assert response.status_code == 403


def test_admin_status_shows_users(client, admin_user, regular_user):
    client.login(username='admin@test.com', password='pass')
    from django.utils import timezone
    WeeklyReport.objects.create(
        user=regular_user, week_start=date(2026, 3, 2),
        submitted_at=timezone.now()
    )
    response = client.get(reverse('admin_status') + '?week=2026-03-02')
    assert response.status_code == 200
    assert '一般ユーザー' in response.content.decode()


def test_admin_summary(client, admin_user, regular_user):
    client.login(username='admin@test.com', password='pass')
    response = client.get(reverse('admin_summary'))
    assert response.status_code == 200


def _summary_row(response, name):
    return next(s for s in response.context['summary'] if s['user'].name == name)


def test_admin_summary_counts_weeks_without_report_rows(client, admin_user, regular_user, monkeypatch):
    """一度も開いていない週（行なし）も未提出回数に数える"""
    import reports.views_admin as va
    from django.utils import timezone
    monkeypatch.setattr(va, 'get_today', lambda: date(2026, 4, 27))  # 今週=4/27、対象週は 4/6,13,20
    User.objects.filter(pk=regular_user.pk).update(created_at=timezone.make_aware(
        timezone.datetime(2026, 1, 1)))
    WeeklyReport.objects.create(user=regular_user, week_start=date(2026, 4, 6),
                                submitted_at=timezone.now())
    WeeklyReport.objects.create(user=regular_user, week_start=date(2026, 4, 13))  # 下書き
    client.login(username='admin@test.com', password='pass')
    row = _summary_row(client.get(reverse('admin_summary')), '一般ユーザー')
    assert row['submitted'] == 1
    assert row['not_submitted'] == 2      # 下書きの週 + 行のない 4/20
    assert row['rate'] == 33


def test_admin_summary_starts_from_join_week(client, admin_user, regular_user, monkeypatch):
    """年度の途中で登録されたユーザーは、登録前の週を未提出に数えない"""
    import reports.views_admin as va
    from django.utils import timezone
    monkeypatch.setattr(va, 'get_today', lambda: date(2026, 4, 27))
    User.objects.filter(pk=regular_user.pk).update(created_at=timezone.make_aware(
        timezone.datetime(2026, 4, 15)))  # 4/13 の週に登録 → 4/13, 4/20 が対象
    client.login(username='admin@test.com', password='pass')
    row = _summary_row(client.get(reverse('admin_summary')), '一般ユーザー')
    assert row['submitted'] == 0
    assert row['not_submitted'] == 2


def test_admin_add_section_valid_and_invalid(client, admin_user):
    from reports.models import QuestionSection
    client.login(username='admin@test.com', password='pass')
    url = reverse('admin_questions')
    r = client.post(url, {'action': 'add_section', 'title': '', 'section_type': 'free_text',
                          'scale_labels': '[]', 'order': '1', 'is_active': 'on'})
    assert r.status_code == 200                       # エラー表示で同じ画面に戻る
    assert 'fx-err' in r.content.decode()
    assert QuestionSection.objects.count() == 0
    r = client.post(url, {'action': 'add_section', 'title': '新セクション', 'section_type': 'select',
                          'scale_labels': '["はい", "いいえ"]', 'order': '1', 'is_active': 'on'})
    assert r.status_code == 302
    s = QuestionSection.objects.get()
    assert s.scale_labels == ['はい', 'いいえ'] and s.is_active


def test_admin_create_user_form(client, admin_user):
    client.login(username='admin@test.com', password='pass')
    url = reverse('admin_users')
    r = client.post(url, {'name': '新人', 'email': 'new@test.com', 'department': '開発1部',
                          'password': 'pw12345678', 'is_trainee': 'on'})
    assert r.status_code == 302
    u = User.objects.get(email='new@test.com')
    assert u.is_trainee and not u.is_admin and u.check_password('pw12345678')
    r = client.post(url, {'name': '', 'email': 'bad', 'password': ''})
    assert r.status_code == 200 and 'fx-err' in r.content.decode()


# --- 月次・年次から週報を開く ---
def _submitted(user, week):
    from django.utils import timezone
    return WeeklyReport.objects.create(user=user, week_start=week, submitted_at=timezone.now())


def test_monthly_links_to_submitted_report(client, admin_user, regular_user):
    _submitted(regular_user, date(2026, 3, 9))
    client.force_login(admin_user)
    r = client.get(reverse('admin_monthly'), {'year': 2026, 'month': 3})
    url = reverse('admin_report', args=[regular_user.id, '2026-03-09'])
    assert url in r.content.decode()


def test_yearly_links_to_submitted_report(client, admin_user, regular_user):
    _submitted(regular_user, date(2026, 5, 4))
    client.force_login(admin_user)
    r = client.get(reverse('admin_yearly'), {'year': 2026})
    assert reverse('admin_report', args=[regular_user.id, '2026-05-04']) in r.content.decode()


def test_report_back_link_returns_to_monthly(client, admin_user, regular_user):
    _submitted(regular_user, date(2026, 3, 9))
    client.force_login(admin_user)
    url = reverse('admin_report', args=[regular_user.id, '2026-03-09'])
    body = client.get(url, {'back': '/mgmt/monthly/?year=2026&month=3'}).content.decode()
    assert 'href="/mgmt/monthly/?year=2026&amp;month=3"' in body
    assert '月次に戻る' in body


@pytest.mark.parametrize('back', ['https://evil.example/', '//evil.example/mgmt/monthly/', '/report/x/'])
def test_report_back_link_rejects_other_urls(client, admin_user, regular_user, back):
    _submitted(regular_user, date(2026, 3, 9))
    client.force_login(admin_user)
    url = reverse('admin_report', args=[regular_user.id, '2026-03-09'])
    body = client.get(url, {'back': back}).content.decode()
    assert '提出状況に戻る' in body
    assert 'evil' not in body
