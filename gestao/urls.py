from django.urls import include, path
from django.contrib.auth import views as auth_views
from gestao import views
from rest_framework.routers import DefaultRouter
from .api_views import  SalaViewSet


app_name = 'gestao'

# Configuração do Router para a API
router = DefaultRouter()
router.register(r'salas', SalaViewSet)

urlpatterns = [
    # Home
    path('', views.home, name='home'),

    # Autenticação
    path('login/', auth_views.LoginView.as_view( template_name='login.html', redirect_authenticated_user=True, ), name='login',),
    path('logout/', auth_views.LogoutView.as_view(), name='logout',),

    # API ENDPOINTS
    path('api/', include(router.urls)),
    
    # CRUD DE SALAS 
    path('sala/nova/', views.sala_criar, name='sala_criar'),
    path('sala/<int:pk>/editar/', views.sala_editar, name='sala_editar'),
    path('sala/<int:pk>/deletar/', views.sala_deletar, name='sala_deletar'),
]
