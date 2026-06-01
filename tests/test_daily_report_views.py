import pytest
from datetime import date
from django.urls import reverse
from django.contrib.auth import get_user_model
from reports.models import DailyReport

User = get_user_model()

pytestmark = pytest.mark.django_db


@pytest.fixture
def trainee(db):
    return User.objects.create_user(
        email='trainee@test.com', password='pass', name='研修生', is_trainee=True
    )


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


# --- メンバービュー ---

def test_daily_report_form_requires_trainee(client, regular_user):
    client.login(username='user@test.com', password='pass')
    response = client.get(reverse('daily_report_form'))
    assert response.status_code == 403


def test_daily_report_form_accessible_to_trainee(client, trainee):
    client.login(username='trainee@test.com', password='pass')
    response = client.get(reverse('daily_report_form'))
    assert response.status_code == 200


def test_daily_report_form_unauthenticated_returns_403(client):
    response = client.get(reverse('daily_report_form'))
    assert response.status_code == 403


def test_daily_report_submit_creates_report(client, trainee):
    client.login(username='trainee@test.com', password='pass')
    response = client.post(reverse('daily_report_form'), {
        'today_work': '作業しました',
        'tomorrow_plan': '明日の予定',
        'learning': '学んだこと',
        'concern': '困っていること',
    })
    assert response.status_code == 302
    assert DailyReport.objects.filter(user=trainee).count() == 1


def test_daily_report_submit_updates_existing(client, trainee):
    today = date.today()
    DailyReport.objects.create(
        user=trainee, date=today,
        today_work='元の作業', tomorrow_plan='元の予定',
        learning='元の学び', concern='元の困り'
    )
    client.login(username='trainee@test.com', password='pass')
    client.post(reverse('daily_report_form'), {
        'today_work': '更新後の作業',
        'tomorrow_plan': '更新後の予定',
        'learning': '更新後の学び',
        'concern': '更新後の困り',
    })
    assert DailyReport.objects.filter(user=trainee).count() == 1
    assert DailyReport.objects.get(user=trainee, date=today).today_work == '更新後の作業'


def test_daily_report_list_accessible_to_trainee(client, trainee):
    client.login(username='trainee@test.com', password='pass')
    response = client.get(reverse('daily_report_list'))
    assert response.status_code == 200


def test_daily_report_list_requires_trainee(client, regular_user):
    client.login(username='user@test.com', password='pass')
    response = client.get(reverse('daily_report_list'))
    assert response.status_code == 403


# --- 管理者ビュー ---

def test_admin_daily_report_list_requires_admin(client, trainee):
    client.login(username='trainee@test.com', password='pass')
    response = client.get(reverse('admin_daily_report_list'))
    assert response.status_code == 403


def test_admin_daily_report_list_shows_trainees(client, admin_user, trainee):
    client.login(username='admin@test.com', password='pass')
    response = client.get(reverse('admin_daily_report_list'))
    assert response.status_code == 200
    assert '研修生' in response.content.decode()


def test_admin_daily_report_member_view(client, admin_user, trainee):
    client.login(username='admin@test.com', password='pass')
    response = client.get(reverse('admin_daily_report_member', args=[trainee.id]))
    assert response.status_code == 200
    assert '研修生' in response.content.decode()


def test_admin_daily_report_detail_marks_as_read(client, admin_user, trainee):
    report = DailyReport.objects.create(
        user=trainee, date=date(2026, 6, 1),
        today_work='作業', tomorrow_plan='予定', learning='学び', concern='なし'
    )
    assert report.is_read is False
    client.login(username='admin@test.com', password='pass')
    response = client.get(
        reverse('admin_daily_report_detail', args=[trainee.id, report.id])
    )
    assert response.status_code == 200
    report.refresh_from_db()
    assert report.is_read is True


def test_admin_daily_report_detail_404_for_wrong_user(client, admin_user, trainee, regular_user):
    report = DailyReport.objects.create(
        user=trainee, date=date(2026, 6, 1),
        today_work='作業', tomorrow_plan='予定', learning='学び', concern='なし'
    )
    client.login(username='admin@test.com', password='pass')
    response = client.get(
        reverse('admin_daily_report_detail', args=[regular_user.id, report.id])
    )
    assert response.status_code == 404
