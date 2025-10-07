from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Count, Avg, Q, F
from django.utils import timezone
from django.http import JsonResponse, Http404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from datetime import timedelta
from .models import *
from django.views.generic import ListView
from django.contrib.auth import logout
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_protect
from django.contrib.auth import login, authenticate
from django.contrib.auth.views import LoginView
from .forms import CustomLoginForm

def home(request):
    """Главная страница с виджетами"""
    
    # Ближайшие события (filter + order_by)
    upcoming_events = Event.objects.filter(
        start_date__gte=timezone.now()
    ).select_related('skatepark', 'organizer').order_by('start_date')[:5]
    
    # Популярные парки (annotate + aggregate functions)
    popular_parks = Skatepark.objects.annotate(
        review_count=Count('reviews'),
        avg_rating=Avg('reviews__rating')
    ).filter(
        review_count__gte=1,
        is_active=True
    ).order_by('-avg_rating', '-review_count')[:6]
    
    # Свежие посты (order_by)
    recent_posts = Post.objects.select_related(
        'author', 'skatepark'
    ).order_by('-created_at')[:8]
    
    # Статистика сообщества (aggregate functions)
    stats = {
        'total_parks': Skatepark.objects.filter(is_active=True).count(),
        'total_events': Event.objects.filter(start_date__gte=timezone.now()).count(),
        'active_users': User.objects.filter(
            post__created_at__gte=timezone.now() - timedelta(days=30)
        ).distinct().count(),
        'avg_park_rating': Skatepark.objects.aggregate(
            avg=Avg('reviews__rating')
        )['avg'] or 0
    }
    
    # Избранные парки для текущего пользователя
    user_favorites = []
    if request.user.is_authenticated:
        user_favorites = FavoritePark.objects.filter(
            user=request.user
        ).values_list('skatepark_id', flat=True)
    
    return render(request, 'home.html', {
        'upcoming_events': upcoming_events,
        'popular_parks': popular_parks,
        'recent_posts': recent_posts,
        'stats': stats,
        'user_favorites': list(user_favorites)
    })

def search(request):
    """Страница поиска"""
    query = request.GET.get('q', '')
    results = {}
    
    if query:
        # Поиск по паркам (__icontains)
        park_results = Skatepark.objects.filter(
            Q(name__icontains=query) |
            Q(city__icontains=query) |
            Q(description__icontains=query),
            is_active=True
        ).annotate(
            review_count=Count('reviews'),
            avg_rating=Avg('reviews__rating')
        )[:10]
        
        # Поиск по событиям (related lookup)
        event_results = Event.objects.filter(
            Q(title__icontains=query) |
            Q(description__icontains=query) |
            Q(skatepark__name__icontains=query),
            start_date__gte=timezone.now()
        ).select_related('skatepark', 'organizer').order_by('start_date')[:10]
        
        # Поиск по постам
        post_results = Post.objects.filter(
            Q(title__icontains=query) |
            Q(content__icontains=query)
        ).select_related('author', 'skatepark').order_by('-created_at')[:10]
        
        results = {
            'parks': park_results,
            'events': event_results,
            'posts': post_results,
        }
    
    return render(request, 'search.html', {
        'query': query,
        'results': results
    })

def skatepark_detail(request, pk):
    """Детальная страница скейт-парка"""
    park = get_object_or_404(
        Skatepark.objects.select_related().prefetch_related('reviews', 'event_set'),
        pk=pk,
        is_active=True
    )
    
    # Аннотируем средний рейтинг
    park = Skatepark.objects.annotate(
        avg_rating=Avg('reviews__rating'),
        review_count=Count('reviews')
    ).get(pk=pk)
    
    # Ближайшие события в этом парке
    upcoming_events = park.event_set.filter(
        start_date__gte=timezone.now()
    ).select_related('organizer').order_by('start_date')[:5]
    
    # Посты связанные с парком
    park_posts = park.post_set.select_related('author').order_by('-created_at')[:10]
    
    # Отзывы
    reviews = park.reviews.select_related('author').order_by('-created_at')
    
    return render(request, 'skatepark_detail.html', {
        'park': park,
        'upcoming_events': upcoming_events,
        'park_posts': park_posts,
        'reviews': reviews
    })

def event_detail(request, pk):
    """Детальная страница события"""
    try:
        event = Event.objects.select_related('skatepark', 'organizer').get(pk=pk)
    except Event.DoesNotExist:
        raise Http404("Событие не найдено")
    
    # Участники события
    participants = event.participants.select_related('userprofile')[:20]
    
    # Проверяем, участвует ли текущий пользователь
    user_participates = False
    if request.user.is_authenticated:
        user_participates = event.participants.filter(id=request.user.id).exists()
    
    return render(request, 'event_detail.html', {
        'event': event,
        'participants': participants,
        'user_participates': user_participates
    })

@login_required
def toggle_favorite(request, park_id):
    """Добавление/удаление парка в избранное"""
    if request.method == 'POST':
        park = get_object_or_404(Skatepark, id=park_id)
        favorite, created = FavoritePark.objects.get_or_create(
            user=request.user,
            skatepark=park
        )
        
        if not created:
            favorite.delete()
            return JsonResponse({'status': 'removed'})
        
        return JsonResponse({'status': 'added'})
    
    return JsonResponse({'status': 'error'})

@login_required
def join_event(request, event_id):
    """Присоединение к событию"""
    event = get_object_or_404(Event, id=event_id)
    
    if request.method == 'POST':
        participation, created = EventParticipation.objects.get_or_create(
            event=event,
            user=request.user,
            defaults={'status': 'registered'}
        )
        
        if created:
            messages.success(request, 'Вы успешно зарегистрировались на событие!')
        else:
            messages.info(request, 'Вы уже зарегистрированы на это событие')
        
        return redirect('event_detail', pk=event_id)
    
    return redirect('event_detail', pk=event_id)

@login_required
def leave_event(request, event_id):
    """Выход из события"""
    event = get_object_or_404(Event, id=event_id)
    
    if request.method == 'POST':
        EventParticipation.objects.filter(
            event=event,
            user=request.user
        ).delete()
        
        messages.success(request, 'Вы вышли из события')
        return redirect('event_detail', pk=event_id)
    
    return redirect('event_detail', pk=event_id)

# Импортируем миксины после определения базовых функций
from .mixins import ModeratorRequiredMixin, AdminRequiredMixin

class ContentModerationView(ModeratorRequiredMixin, ListView):
    """Страница модерации контента - только для модераторов и админов"""
    template_name = 'moderation/content.html'
    model = Post
    context_object_name = 'posts'
    
    def get_queryset(self):
        return Post.objects.all().order_by('-created_at')[:50]
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['reviews_count'] = Review.objects.count()
        context['events_count'] = Event.objects.count()
        return context

class UserManagementView(AdminRequiredMixin, ListView):
    """Страница управления пользователями - только для админов"""
    template_name = 'admin/users.html'
    model = User
    context_object_name = 'users'
    
    def get_queryset(self):
        return User.objects.all().select_related('role').order_by('-date_joined')

@login_required
def delete_post(request, pk):
    """Удаление поста с проверкой прав"""
    post = get_object_or_404(Post, pk=pk)
    
    # Проверка прав: можно удалять только свои посты или быть модератором
    can_delete = (
        request.user == post.author or 
        (hasattr(request.user, 'role') and request.user.role.is_moderator())
    )
    
    if not can_delete:
        messages.error(request, "У вас нет прав для удаления этого поста")
        return redirect('home')
    
    if request.method == 'POST':
        post_title = post.title
        post.delete()
        messages.success(request, f'Пост "{post_title}" удален')
        return redirect('home')
    
    return render(request, 'posts/delete_confirm.html', {'post': post})

@login_required
def delete_review(request, review_id):
    """Удаление отзыва с проверкой прав"""
    review = get_object_or_404(Review, pk=review_id)
    
    # Проверка прав: можно удалять только свои отзывы или быть модератором
    can_delete = (
        request.user == review.author or 
        (hasattr(request.user, 'role') and request.user.role.is_moderator())
    )
    
    if not can_delete:
        messages.error(request, "У вас нет прав для удаления этого отзыва")
        return redirect('skatepark_detail', pk=review.skatepark.id)
    
    park_id = review.skatepark.id
    review.delete()
    messages.success(request, 'Отзыв удален')
    return redirect('skatepark_detail', pk=park_id)

def switch_user(request, user_id):
    """Переключение между пользователями (только для админов)"""
    if not (request.user.is_authenticated and hasattr(request.user, 'role') and request.user.role.is_admin()):
        raise PermissionDenied("Требуются права администратора")
    
    target_user = get_object_or_404(User, id=user_id)
    
    # Сохраняем оригинального пользователя в сессии
    if 'original_user_id' not in request.session:
        request.session['original_user_id'] = request.user.id
    
    # Логинимся под целевым пользователем
    login(request, target_user, backend='django.contrib.auth.backends.ModelBackend')
    
    messages.success(request, f'Вы вошли как {target_user.username}')
    return redirect('home')

def switch_back(request):
    """Возврат к оригинальному пользователю"""
    original_user_id = request.session.get('original_user_id')
    if not original_user_id:
        messages.error(request, 'Не найден оригинальный пользователь')
        return redirect('home')
    
    original_user = get_object_or_404(User, id=original_user_id)
    login(request, original_user, backend='django.contrib.auth.backends.ModelBackend')
    
    # Очищаем сессию
    if 'original_user_id' in request.session:
        del request.session['original_user_id']
    
    messages.success(request, f'Вы вернулись к пользователю {original_user.username}')
    return redirect('home')

def user_profile(request, username):
    """Страница профиля пользователя"""
    profile_user = get_object_or_404(User, username=username)
    user_posts = Post.objects.filter(author=profile_user).order_by('-created_at')[:10]
    user_reviews = Review.objects.filter(author=profile_user).order_by('-created_at')[:10]
    user_events = Event.objects.filter(organizer=profile_user).order_by('-start_date')[:10]
    
    context = {
        'profile_user': profile_user,
        'user_posts': user_posts,
        'user_reviews': user_reviews,
        'user_events': user_events,
        'is_own_profile': request.user == profile_user,
    }
    
    return render(request, 'users/profile.html', context)

@login_required
def my_favorites(request):
    """Страница избранных парков пользователя"""
    favorite_parks = FavoritePark.objects.filter(user=request.user).select_related('skatepark')
    
    return render(request, 'users/favorites.html', {
        'favorite_parks': favorite_parks
    })

from django.contrib.auth import logout
from django.shortcuts import redirect

def simple_logout(request):
    """Простой выход - разрешаем GET запросы"""
    logout(request)
    return redirect('home')

class CustomLoginView(LoginView):
    template_name = 'registration/login.html'
    authentication_form = CustomLoginForm
    
    def form_valid(self, form):
        """Дополнительная логика после успешного входа"""
        response = super().form_valid(form)
        messages.success(self.request, f'Добро пожаловать, {self.request.user.username}!')
        return response