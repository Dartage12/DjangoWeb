from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Count, Avg, Q, F
from django.utils import timezone
from django.http import JsonResponse, Http404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from datetime import timedelta
from .models import *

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