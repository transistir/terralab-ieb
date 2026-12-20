from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('allauth.urls')),
    path('ieb/', include('ieb.urls')),
    path('', RedirectView.as_view(url='/ieb/', permanent=False)),
]

# Issue #63 (63.1): o static(MEDIA_URL) do DEBUG foi removido — /media/ não
# é servida pelo Django nem em desenvolvimento; os anexos saem apenas pelas
# rotas autenticadas /ieb/midia/... (ieb.views.midia_protegida).
