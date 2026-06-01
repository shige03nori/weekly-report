# 新人研修用 日報提出機能 実装計画

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 研修中の新人が毎日日報を提出し、管理者が既読管理付きで確認できる機能を `reports` アプリに追加する

**Architecture:** `accounts.User` に `is_trainee` フラグを追加して研修生を識別し、`reports.DailyReport` モデル（1日1件・編集可）で日報を管理する。メンバー向けビュー2本・管理者向けビュー3本をそれぞれ既存の `views.py` / `views_admin.py` に追加し、既存のテンプレート・URL パターンと統一した構成で実装する。

**Tech Stack:** Django 4.x, pytest-django, Bootstrap 5.3（既存のダークテーマ）

---

## ファイル構成

| 操作 | ファイル | 内容 |
|------|---------|------|
| Modify | `accounts/models.py` | `is_trainee` フィールド追加 |
| Modify | `reports/forms_admin.py` | `UserEditForm` / `UserCreateForm` に `is_trainee` 追加 |
| Modify | `reports/models.py` | `DailyReport` モデル追加 |
| Modify | `reports/views.py` | `trainee_required` デコレーター・日報ビュー2本追加 |
| Modify | `reports/views_admin.py` | 管理者向け日報ビュー3本追加 |
| Modify | `reports/urls.py` | 日報 URL パターン5本追加 |
| Create | `templates/reports/daily_report_form.html` | メンバー向け日報フォーム |
| Create | `templates/reports/daily_report_list.html` | メンバー向け日報履歴一覧 |
| Create | `templates/reports/admin_daily_report_list.html` | 管理者向け研修生一覧 |
| Create | `templates/reports/admin_daily_report_member.html` | 管理者向け個人日報一覧 |
| Create | `templates/reports/admin_daily_report_detail.html` | 管理者向け日報詳細 |
| Modify | `templates/reports/admin_base.html` | ナビに「日報管理」追加 |
| Modify | `templates/reports/home.html` | 研修生向けリンク追加 |
| Modify | `tests/test_accounts.py` | `is_trainee` テスト追加 |
| Modify | `tests/test_models.py` | `DailyReport` モデルテスト追加 |
| Create | `tests/test_daily_report_views.py` | ビューテスト |

---

## Task 1: `is_trainee` フィールドの追加

**Files:**
- Modify: `accounts/models.py:27`
- Modify: `reports/forms_admin.py:22-23` および `34-35`
- Modify: `tests/test_accounts.py`

- [ ] **Step 1: 失敗するテストを書く**

`tests/test_accounts.py` の末尾に追加：

```python
@pytest.mark.django_db
def test_user_is_trainee_default_false():
    user = User.objects.create_user(
        email='trainee@example.com', password='pass', name='研修生'
    )
    assert user.is_trainee is False


@pytest.mark.django_db
def test_user_is_trainee_can_be_set():
    user = User.objects.create_user(
        email='trainee@example.com', password='pass', name='研修生', is_trainee=True
    )
    assert user.is_trainee is True
```

- [ ] **Step 2: テストが失敗することを確認**

```
pytest tests/test_accounts.py::test_user_is_trainee_default_false -v
```

期待結果: `AttributeError: 'User' object has no attribute 'is_trainee'`

- [ ] **Step 3: `accounts/models.py` に `is_trainee` を追加**

`is_admin` フィールドの直後（27行目）に追加：

```python
    is_admin = models.BooleanField(default=False, verbose_name='管理者')
    is_trainee = models.BooleanField(default=False, verbose_name='研修中')
    is_active = models.BooleanField(default=True, verbose_name='有効')
```

- [ ] **Step 4: マイグレーションを作成・適用**

```
python manage.py makemigrations accounts
python manage.py migrate
```

期待結果: `Running migrations: Applying accounts.000X_alter_user_is_trainee...OK`

- [ ] **Step 5: テストが通ることを確認**

```
pytest tests/test_accounts.py -v
```

期待結果: 既存テスト含め全 PASS

- [ ] **Step 6: `reports/forms_admin.py` の `UserCreateForm` を更新**

`UserCreateForm.Meta.fields` に `'is_trainee'` を追加：

```python
class UserCreateForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput, label='パスワード')

    class Meta:
        model = User
        fields = ['email', 'name', 'department', 'is_admin', 'is_trainee', 'password']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
        return user
```

- [ ] **Step 7: `reports/forms_admin.py` の `UserEditForm` を更新**

```python
class UserEditForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['email', 'name', 'department', 'is_admin', 'is_trainee']
```

- [ ] **Step 8: コミット**

```bash
git add accounts/models.py accounts/migrations/ reports/forms_admin.py tests/test_accounts.py
git commit -m "feat: add is_trainee field to User model"
```

---

## Task 2: `DailyReport` モデルの追加

**Files:**
- Modify: `reports/models.py`（末尾に追加）
- Modify: `tests/test_models.py`

- [ ] **Step 1: 失敗するテストを書く**

`tests/test_models.py` の先頭 import に `DailyReport, IntegrityError` を追加し、末尾にテストを追加：

```python
import pytest
from datetime import date
from django.db import IntegrityError
from django.contrib.auth import get_user_model
from reports.models import WeeklyReport, QuestionSection, QuestionItem, Answer, Q1ProjectField, DailyReport

# ... 既存のテストはそのまま ...

@pytest.mark.django_db
def test_daily_report_is_read_default_false(user):
    report = DailyReport.objects.create(
        user=user, date=date(2026, 6, 1),
        today_work='作業', tomorrow_plan='予定', learning='学び', concern='なし'
    )
    assert report.is_read is False


@pytest.mark.django_db
def test_daily_report_str(user):
    report = DailyReport.objects.create(
        user=user, date=date(2026, 6, 1),
        today_work='作業', tomorrow_plan='予定', learning='学び', concern='なし'
    )
    assert str(report) == 'テスト - 2026-06-01'


@pytest.mark.django_db
def test_daily_report_unique_per_user_date(user):
    DailyReport.objects.create(
        user=user, date=date(2026, 6, 1),
        today_work='作業', tomorrow_plan='予定', learning='学び', concern='なし'
    )
    with pytest.raises(IntegrityError):
        DailyReport.objects.create(
            user=user, date=date(2026, 6, 1),
            today_work='別の作業', tomorrow_plan='予定', learning='学び', concern='なし'
        )
```

- [ ] **Step 2: テストが失敗することを確認**

```
pytest tests/test_models.py::test_daily_report_is_read_default_false -v
```

期待結果: `ImportError: cannot import name 'DailyReport' from 'reports.models'`

- [ ] **Step 3: `reports/models.py` に `DailyReport` を追加**

`OneOnOneAnswer` クラスの後（ファイル末尾）に追加：

```python
class DailyReport(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='daily_reports',
        verbose_name='ユーザー',
    )
    date = models.DateField(verbose_name='対象日')
    today_work = models.TextField(blank=True, verbose_name='今日やったこと')
    tomorrow_plan = models.TextField(blank=True, verbose_name='明日やる予定')
    learning = models.TextField(blank=True, verbose_name='気づき・学び')
    concern = models.TextField(blank=True, verbose_name='困っていること')
    submitted_at = models.DateTimeField(auto_now_add=True, verbose_name='提出日時')
    is_read = models.BooleanField(default=False, verbose_name='既読')

    class Meta:
        unique_together = ('user', 'date')
        ordering = ['-date']
        verbose_name = '日報'
        verbose_name_plural = '日報'

    def __str__(self):
        return f'{self.user.name} - {self.date}'
```

- [ ] **Step 4: マイグレーションを作成・適用**

```
python manage.py makemigrations reports
python manage.py migrate
```

期待結果: `Running migrations: Applying reports.000X_add_dailyreport...OK`

- [ ] **Step 5: テストが通ることを確認**

```
pytest tests/test_models.py -v
```

期待結果: 全 PASS

- [ ] **Step 6: コミット**

```bash
git add reports/models.py reports/migrations/ tests/test_models.py
git commit -m "feat: add DailyReport model"
```

---

## Task 3: メンバー向けビュー + テンプレート + URL

**Files:**
- Modify: `reports/views.py`
- Modify: `reports/urls.py`
- Create: `templates/reports/daily_report_form.html`
- Create: `templates/reports/daily_report_list.html`
- Create: `tests/test_daily_report_views.py`

- [ ] **Step 1: テストファイルを作成**

`tests/test_daily_report_views.py` を新規作成：

```python
import pytest
from datetime import date
from django.urls import reverse
from django.contrib.auth import get_user_model
from reports.models import DailyReport

User = get_user_model()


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
```

- [ ] **Step 2: テストが失敗することを確認（URL 未登録）**

```
pytest tests/test_daily_report_views.py::test_daily_report_form_accessible_to_trainee -v
```

期待結果: `NoReverseMatch: Reverse for 'daily_report_form' not found`

- [ ] **Step 3: `reports/views.py` の先頭に import を追加**

既存の import 行を以下のように更新する：

```python
from datetime import date, datetime, timedelta
from functools import wraps
from django.utils import timezone
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from .models import (
    WeeklyReport, Q1ProjectField, Q1FieldTemplate,
    QuestionSection, QuestionItem, Answer, DailyReport
)
from .utils import get_week_start, is_editable_week, today as get_today
```

- [ ] **Step 4: `reports/views.py` に `trainee_required` と2つのビューを追加**

ファイル末尾（`oneone_member_detail_view` の後）に追加：

```python
def trainee_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_trainee:
            return HttpResponseForbidden('アクセス権限がありません')
        return view_func(request, *args, **kwargs)
    return wrapper


@trainee_required
def daily_report_form_view(request):
    today = get_today()
    report = DailyReport.objects.filter(user=request.user, date=today).first()

    if request.method == 'POST':
        defaults = {
            'today_work': request.POST.get('today_work', ''),
            'tomorrow_plan': request.POST.get('tomorrow_plan', ''),
            'learning': request.POST.get('learning', ''),
            'concern': request.POST.get('concern', ''),
        }
        report, _ = DailyReport.objects.update_or_create(
            user=request.user, date=today, defaults=defaults
        )
        messages.success(request, '日報を保存しました')
        return redirect('daily_report_form')

    return render(request, 'reports/daily_report_form.html', {
        'report': report,
        'today': today,
    })


@trainee_required
def daily_report_list_view(request):
    reports = DailyReport.objects.filter(user=request.user).order_by('-date')
    return render(request, 'reports/daily_report_list.html', {'reports': reports})
```

- [ ] **Step 5: `reports/urls.py` にメンバー向け URL を追加**

既存の `urlpatterns` リストの末尾に追加：

```python
    # メンバー向け日報
    path('daily/', views.daily_report_form_view, name='daily_report_form'),
    path('daily/history/', views.daily_report_list_view, name='daily_report_list'),
```

- [ ] **Step 6: テストが通ることを確認**

```
pytest tests/test_daily_report_views.py -k "not admin" -v
```

期待結果: メンバー向けテスト全 PASS（テンプレートがないため TemplateDoesNotExist が出る場合は次ステップへ）

- [ ] **Step 7: `templates/reports/daily_report_form.html` を作成**

```html
{% extends 'base.html' %}
{% block title %}日報提出 - 週報システム{% endblock %}
{% block content %}
<div class="d-flex justify-content-between align-items-center mb-4">
  <h4 class="mb-0">日報（{{ today|date:"Y年m月d日" }}）</h4>
  <a href="{% url 'daily_report_list' %}" class="btn btn-sm btn-outline-secondary">過去の日報 →</a>
</div>

{% if report %}
  <p class="text-secondary small">提出済み。内容を編集して保存できます。</p>
{% endif %}

<form method="post">
  {% csrf_token %}
  <div class="mb-3">
    <label class="form-label fw-bold">今日やったこと</label>
    <textarea name="today_work" class="form-control bg-dark text-light border-secondary" rows="4">{{ report.today_work|default:'' }}</textarea>
  </div>
  <div class="mb-3">
    <label class="form-label fw-bold">明日やる予定</label>
    <textarea name="tomorrow_plan" class="form-control bg-dark text-light border-secondary" rows="3">{{ report.tomorrow_plan|default:'' }}</textarea>
  </div>
  <div class="mb-3">
    <label class="form-label fw-bold">気づき・学び</label>
    <textarea name="learning" class="form-control bg-dark text-light border-secondary" rows="3">{{ report.learning|default:'' }}</textarea>
  </div>
  <div class="mb-3">
    <label class="form-label fw-bold">困っていること・相談したいこと</label>
    <textarea name="concern" class="form-control bg-dark text-light border-secondary" rows="3">{{ report.concern|default:'' }}</textarea>
  </div>
  <div class="d-flex gap-2 form-submit-buttons">
    <button type="submit" class="btn btn-primary">保存する</button>
  </div>
</form>
{% endblock %}
```

- [ ] **Step 8: `templates/reports/daily_report_list.html` を作成**

```html
{% extends 'base.html' %}
{% block title %}日報履歴 - 週報システム{% endblock %}
{% block content %}
<div class="d-flex justify-content-between align-items-center mb-4">
  <h4 class="mb-0">日報履歴</h4>
  <a href="{% url 'daily_report_form' %}" class="btn btn-sm btn-primary">今日の日報</a>
</div>

{% if reports %}
  <table class="table table-hover">
    <thead>
      <tr>
        <th>日付</th>
        <th>今日やったこと（抜粋）</th>
      </tr>
    </thead>
    <tbody>
      {% for report in reports %}
      <tr>
        <td class="text-nowrap">{{ report.date|date:"Y-m-d" }}</td>
        <td class="text-secondary">{{ report.today_work|truncatechars:60 }}</td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
{% else %}
  <p class="text-secondary">まだ日報はありません。</p>
{% endif %}
{% endblock %}
```

- [ ] **Step 9: テストが全て通ることを確認**

```
pytest tests/test_daily_report_views.py -k "not admin" -v
```

期待結果: 全 PASS

- [ ] **Step 10: コミット**

```bash
git add reports/views.py reports/urls.py templates/reports/daily_report_form.html templates/reports/daily_report_list.html tests/test_daily_report_views.py
git commit -m "feat: add member daily report views and templates"
```

---

## Task 4: 管理者向けビュー + テンプレート + URL

**Files:**
- Modify: `reports/views_admin.py`
- Modify: `reports/urls.py`
- Create: `templates/reports/admin_daily_report_list.html`
- Create: `templates/reports/admin_daily_report_member.html`
- Create: `templates/reports/admin_daily_report_detail.html`
- Modify: `tests/test_daily_report_views.py`

- [ ] **Step 1: 管理者向けテストを `tests/test_daily_report_views.py` に追記**

ファイル末尾に追加：

```python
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
    # regular_user の ID で trainee の日報にアクセス → 404
    response = client.get(
        reverse('admin_daily_report_detail', args=[regular_user.id, report.id])
    )
    assert response.status_code == 404
```

- [ ] **Step 2: テストが失敗することを確認**

```
pytest tests/test_daily_report_views.py::test_admin_daily_report_list_shows_trainees -v
```

期待結果: `NoReverseMatch: Reverse for 'admin_daily_report_list' not found`

- [ ] **Step 3: `reports/views_admin.py` の import を更新**

6行目と8行目を更新：

```python
from django.shortcuts import get_object_or_404, redirect, render
from .models import WeeklyReport, QuestionSection, Q1FieldTemplate, DailyReport
```

- [ ] **Step 4: `reports/views_admin.py` 末尾に管理者向け日報ビュー3本を追加**

```python
@admin_required
def admin_daily_report_list_view(request):
    trainees = User.objects.filter(is_trainee=True, is_active=True).order_by('name')
    today = get_today()
    trainees_data = []
    for trainee in trainees:
        submitted_today = DailyReport.objects.filter(user=trainee, date=today).exists()
        unread_count = DailyReport.objects.filter(user=trainee, is_read=False).count()
        trainees_data.append({
            'user': trainee,
            'submitted_today': submitted_today,
            'unread_count': unread_count,
        })
    return render(request, 'reports/admin_daily_report_list.html', {
        'trainees_data': trainees_data,
        'today': today,
    })


@admin_required
def admin_daily_report_member_view(request, user_id):
    trainee = get_object_or_404(User, id=user_id, is_trainee=True)
    reports = DailyReport.objects.filter(user=trainee).order_by('-date')
    return render(request, 'reports/admin_daily_report_member.html', {
        'trainee': trainee,
        'reports': reports,
    })


@admin_required
def admin_daily_report_detail_view(request, user_id, pk):
    trainee = get_object_or_404(User, id=user_id, is_trainee=True)
    report = get_object_or_404(DailyReport, id=pk, user=trainee)
    if not report.is_read:
        report.is_read = True
        report.save(update_fields=['is_read'])
    return render(request, 'reports/admin_daily_report_detail.html', {
        'trainee': trainee,
        'report': report,
    })
```

- [ ] **Step 5: `reports/urls.py` に管理者向け URL を追加**

Task 3 で追加したメンバー向け URL の後に追加：

```python
    # 管理者向け日報
    path('mgmt/daily/', views_admin.admin_daily_report_list_view, name='admin_daily_report_list'),
    path('mgmt/daily/<int:user_id>/', views_admin.admin_daily_report_member_view, name='admin_daily_report_member'),
    path('mgmt/daily/<int:user_id>/<int:pk>/', views_admin.admin_daily_report_detail_view, name='admin_daily_report_detail'),
```

- [ ] **Step 6: テストが通ることを確認（テンプレートなしでも確認）**

```
pytest tests/test_daily_report_views.py::test_admin_daily_report_list_requires_admin -v
```

期待結果: PASS（テンプレートがない場合は TemplateDoesNotExist が出るので次ステップへ）

- [ ] **Step 7: `templates/reports/admin_daily_report_list.html` を作成**

```html
{% extends 'reports/admin_base.html' %}
{% block admin_content %}
<h4 class="mb-4">日報管理</h4>

<table class="table table-hover">
  <thead>
    <tr>
      <th>研修生</th>
      <th>部署</th>
      <th>今日の提出</th>
      <th>未読件数</th>
    </tr>
  </thead>
  <tbody>
    {% for item in trainees_data %}
    <tr>
      <td>
        <a href="{% url 'admin_daily_report_member' user_id=item.user.id %}">{{ item.user.name }}</a>
      </td>
      <td class="text-secondary">{{ item.user.department|default:"—" }}</td>
      <td>
        {% if item.submitted_today %}
          <span class="badge bg-success">提出済み</span>
        {% else %}
          <span class="text-danger small">未提出</span>
        {% endif %}
      </td>
      <td>
        {% if item.unread_count %}
          <span class="badge bg-warning text-dark">{{ item.unread_count }}件</span>
        {% else %}
          <span class="text-secondary">—</span>
        {% endif %}
      </td>
    </tr>
    {% empty %}
    <tr><td colspan="4" class="text-secondary">研修中のメンバーはいません</td></tr>
    {% endfor %}
  </tbody>
</table>
{% endblock %}
```

- [ ] **Step 8: `templates/reports/admin_daily_report_member.html` を作成**

```html
{% extends 'reports/admin_base.html' %}
{% block admin_content %}
<div class="d-flex justify-content-between align-items-center mb-4">
  <h4 class="mb-0">{{ trainee.name }} の日報一覧</h4>
  <a href="{% url 'admin_daily_report_list' %}" class="btn btn-sm btn-outline-secondary">← 研修生一覧</a>
</div>

<table class="table table-hover">
  <thead>
    <tr>
      <th>日付</th>
      <th>今日やったこと（抜粋）</th>
      <th>状態</th>
    </tr>
  </thead>
  <tbody>
    {% for report in reports %}
    <tr>
      <td class="text-nowrap">
        <a href="{% url 'admin_daily_report_detail' user_id=trainee.id pk=report.id %}">
          {{ report.date|date:"Y-m-d" }}
        </a>
      </td>
      <td class="text-secondary">{{ report.today_work|truncatechars:60 }}</td>
      <td>
        {% if report.is_read %}
          <span class="text-secondary small">既読</span>
        {% else %}
          <span class="badge bg-warning text-dark">未読</span>
        {% endif %}
      </td>
    </tr>
    {% empty %}
    <tr><td colspan="3" class="text-secondary">日報はありません</td></tr>
    {% endfor %}
  </tbody>
</table>
{% endblock %}
```

- [ ] **Step 9: `templates/reports/admin_daily_report_detail.html` を作成**

```html
{% extends 'reports/admin_base.html' %}
{% block admin_content %}
<div class="d-flex justify-content-between align-items-center mb-4">
  <div>
    <h4 class="mb-1">{{ trainee.name }} の日報</h4>
    <small class="text-secondary">
      {{ report.date|date:"Y-m-d" }} ／ 提出: {{ report.submitted_at|date:"Y-m-d H:i" }}
    </small>
  </div>
  <a href="{% url 'admin_daily_report_member' user_id=trainee.id %}" class="btn btn-sm btn-outline-secondary">← 一覧</a>
</div>

<div class="mb-4">
  <h6 class="text-warning">今日やったこと</h6>
  <p class="text-light" style="white-space: pre-wrap;">{{ report.today_work|default:"（未記入）" }}</p>
</div>
<div class="mb-4">
  <h6 class="text-warning">明日やる予定</h6>
  <p class="text-light" style="white-space: pre-wrap;">{{ report.tomorrow_plan|default:"（未記入）" }}</p>
</div>
<div class="mb-4">
  <h6 class="text-warning">気づき・学び</h6>
  <p class="text-light" style="white-space: pre-wrap;">{{ report.learning|default:"（未記入）" }}</p>
</div>
<div class="mb-4">
  <h6 class="text-warning">困っていること・相談したいこと</h6>
  <p class="text-light" style="white-space: pre-wrap;">{{ report.concern|default:"（未記入）" }}</p>
</div>
{% endblock %}
```

- [ ] **Step 10: 管理者向けテストが全て通ることを確認**

```
pytest tests/test_daily_report_views.py -v
```

期待結果: 全 PASS

- [ ] **Step 11: コミット**

```bash
git add reports/views_admin.py reports/urls.py templates/reports/admin_daily_report_list.html templates/reports/admin_daily_report_member.html templates/reports/admin_daily_report_detail.html tests/test_daily_report_views.py
git commit -m "feat: add admin daily report views and templates"
```

---

## Task 5: ナビゲーション追加

**Files:**
- Modify: `templates/reports/admin_base.html`
- Modify: `templates/reports/home.html`

- [ ] **Step 1: `templates/reports/admin_base.html` にナビリンクを追加**

`1on1` リンクの直後（39行目の `</a>` の後）に追加：

```html
  <a class="nav-link {% if request.resolver_match.url_name == 'admin_daily_report_list' or request.resolver_match.url_name == 'admin_daily_report_member' or request.resolver_match.url_name == 'admin_daily_report_detail' %}active bg-primary{% else %}text-secondary border border-secondary{% endif %}"
     href="{% url 'admin_daily_report_list' %}">日報管理</a>
```

- [ ] **Step 2: 管理者画面のナビが表示されることを確認**

```
pytest tests/test_daily_report_views.py::test_admin_daily_report_list_shows_trainees -v
```

期待結果: PASS（ナビリンクは画面確認で）

- [ ] **Step 3: `templates/reports/home.html` に研修生向けセクションを追加**

`1on1` リンク（67〜69行目）の後に追加：

```html
{% if user.is_trainee %}
<div class="mt-4 d-flex align-items-center gap-3 flex-wrap">
  <a href="{% url 'daily_report_form' %}" class="btn btn-primary btn-sm">今日の日報を提出する</a>
  <a href="{% url 'daily_report_list' %}" class="text-secondary small">過去の日報を見る →</a>
</div>
{% endif %}
```

- [ ] **Step 4: 全テストが通ることを確認**

```
pytest -v
```

期待結果: 全 PASS

- [ ] **Step 5: コミット**

```bash
git add templates/reports/admin_base.html templates/reports/home.html
git commit -m "feat: add daily report navigation links"
```

---

## 完了確認

- [ ] `pytest -v` で全テストが PASS
- [ ] 研修生ユーザーで `/daily/` にアクセスしてフォームが表示される
- [ ] 日報を提出後に再度アクセスすると編集モードで開く
- [ ] 管理者画面のナビに「日報管理」が表示される
- [ ] 管理者が日報詳細を開くと `is_read=True` になる
