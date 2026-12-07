import pytest


@pytest.fixture(autouse=True)
def _plain_static_storage(settings):
    """テストでは collectstatic を実行しないので、マニフェスト不要のストレージを使う。"""
    settings.STORAGES = {
        **settings.STORAGES,
        'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
    }
