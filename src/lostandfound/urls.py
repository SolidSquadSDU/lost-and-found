from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from django.views.generic import RedirectView

from accounts.views import sso_login_view

from .views import health_view

urlpatterns = [
    # Admin sign-in also goes through SSO; there is no password login.
    path('admin/login/', sso_login_view),
    path('admin/', admin.site.urls),
    path('health/', health_view, name='health'),
    path('', RedirectView.as_view(pattern_name='item_list'), name='home'),
    path('accounts/', include('accounts.urls')),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    # Stand-in for the external SDU SSO service.
    path('sso/', include('fake_sso.urls')),
    path('items/', include('items.urls')),
    path('claims/', include('claims.urls')),
    path('notifications/', include('notifications.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)  # serves only when DEBUG
