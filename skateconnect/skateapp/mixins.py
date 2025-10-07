from django.core.exceptions import PermissionDenied
from django.contrib.auth.mixins import UserPassesTestMixin
from django.shortcuts import redirect
from django.contrib.auth.mixins import LoginRequiredMixin

class ModeratorRequiredMixin(UserPassesTestMixin):
    """Только для модераторов и админов"""
    def test_func(self):
        user = self.request.user
        return user.is_authenticated and hasattr(user, 'role') and user.role.is_moderator()
    
    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            raise PermissionDenied("У вас нет прав модератора")
        return redirect('/admin/login/')

class AdminRequiredMixin(UserPassesTestMixin):
    """Только для админов"""
    def test_func(self):
        user = self.request.user
        return user.is_authenticated and hasattr(user, 'role') and user.role.is_admin()
    
    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            raise PermissionDenied("Требуются права администратора")
        return redirect('/admin/login/')

class AuthRequiredMixin(LoginRequiredMixin):
    """Миксин для требующий аутентификации"""
    login_url = '/login/'
    
    def handle_no_permission(self):
        return redirect(self.login_url)