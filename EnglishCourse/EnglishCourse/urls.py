from django.contrib import admin
from django.urls import path, include
from django.contrib.auth.views import LoginView, LogoutView

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # ВАЖНО: Замените 'english/login.html' на реальное имя вашего HTML-файла формы входа!
    path('login/', LoginView.as_view(template_name='english/login.html'), name='login'),
    
    path('logout/', LogoutView.as_view(next_page='login'), name='logout'),
    
    path('', include('english.urls')), 
]