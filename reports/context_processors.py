def nav(request):
    """共通レイアウト用: 管理者エリアを表示中かどうか"""
    path = request.path
    return {'in_admin_area': path.startswith('/mgmt/') or path.startswith('/admin-view/')}
