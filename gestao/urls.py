from django.urls import include, path, re_path
from django.contrib.auth import views as auth_views
from gestao import views
from rest_framework.routers import DefaultRouter
from .api_views import SalaViewSet, RackViewSet, DeviceViewSet, TelemetryLogViewSet
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .forms import AgentBlockAuthenticationForm

app_name = 'gestao'

# Configuração do Router para a API
router = DefaultRouter()
router.trailing_slash = r'/?'
router.register(r'salas', SalaViewSet)
router.register(r'racks', RackViewSet)
router.register(r'devices', DeviceViewSet)
router.register(r'logs', TelemetryLogViewSet)

urlpatterns = [
    # Home
    path('', views.home, name='home'),

    # Autenticação
    path('login/', auth_views.LoginView.as_view( template_name='login.html', redirect_authenticated_user=True, form_class=AgentBlockAuthenticationForm ), name='login',),
    path('logout/', auth_views.LogoutView.as_view(), name='logout',),

    # API ENDPOINTS
    path('api/', include(router.urls)),
    
    # CRUD DE SALAS 
    path('sala/nova/', views.sala_criar, name='sala_criar'),
    path('sala/<int:pk>/', views.sala_detalhe, name='sala_detalhe'),
    path('sala/<int:pk>/editar/', views.sala_editar, name='sala_editar'),
    path('sala/<int:pk>/deletar/', views.sala_deletar, name='sala_deletar'),

    # CRUD DE RACKS
    path('rack/novo/', views.rack_criar, name='rack_criar'),
    path('rack/<int:pk>/', views.rack_detalhe, name='rack_detalhe'),
    path('rack/<int:pk>/editar/', views.rack_editar, name='rack_editar'),
    path('rack/<int:pk>/deletar/', views.rack_deletar, name='rack_deletar'),

    # DEVICES
    path('devices/nao-vinculados/', views.devices_nao_vinculados, name='devices_nao_vinculados'),
    path('device/<int:pk>/', views.device_detalhe, name='device_detalhe'),
    path('device/<int:pk>/vincular/', views.device_vincular, name='device_vincular'),
    path('device/<int:pk>/desvincular/', views.device_desvincular, name='device_desvincular'),
    path('device/<int:pk>/editar-apelido/', views.device_editar_apelido, name='device_editar_apelido'),

    re_path(r'^api/token/?$', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    re_path(r'^api/token/refresh/?$', TokenRefreshView.as_view(), name='token_refresh'),
]
