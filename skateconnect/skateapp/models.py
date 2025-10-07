from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone

def user_avatar_path(instance, filename):
    return f'avatars/user_{instance.user.id}/{filename}'

def post_image_path(instance, filename):
    return f'posts/user_{instance.author.id}/{filename}'

class SkillLevel(models.Model):
    name = models.CharField(max_length=50, verbose_name="Название уровня")
    description = models.TextField(verbose_name="Описание")
    order = models.IntegerField(default=0, verbose_name="Порядок")
    
    class Meta:
        verbose_name = "Уровень навыка"
        verbose_name_plural = "Уровни навыков"
        ordering = ['order']
    
    def __str__(self):
        return self.name

class Skatepark(models.Model):
    name = models.CharField(max_length=200, verbose_name="Название парка")
    address = models.TextField(verbose_name="Адрес")
    city = models.CharField(max_length=100, verbose_name="Город")
    description = models.TextField(blank=True, verbose_name="Описание")
    main_image = models.ImageField(upload_to='skateparks/', blank=True, null=True, verbose_name="Главное изображение")
    website = models.URLField(blank=True, verbose_name="Сайт парка")
    latitude = models.FloatField(null=True, blank=True, verbose_name="Широта")
    longitude = models.FloatField(null=True, blank=True, verbose_name="Долгота")
    rating = models.FloatField(default=0.0, verbose_name="Рейтинг")
    is_active = models.BooleanField(default=True, verbose_name="Активный")
    is_featured = models.BooleanField(default=False, verbose_name="Рекомендуемый")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    
    class Meta:
        verbose_name = "Скейт-парк"
        verbose_name_plural = "Скейт-парки"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} ({self.city})"
    
    def get_absolute_url(self):
        return reverse('skatepark_detail', kwargs={'pk': self.pk})
    
    def average_rating(self):
        from django.db.models import Avg
        result = self.reviews.aggregate(Avg('rating'))
        return round(result['rating__avg'], 2) if result['rating__avg'] else 0.0
    
    def review_count(self):
        return self.reviews.count()

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, verbose_name="Пользователь")
    bio = models.TextField(blank=True, verbose_name="О себе")
    skill_level = models.ForeignKey(SkillLevel, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Уровень навыка")
    avatar = models.ImageField(upload_to=user_avatar_path, null=True, blank=True, verbose_name="Аватар")
    home_park = models.ForeignKey(Skatepark, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Домашний парк")
    birth_date = models.DateField(null=True, blank=True, verbose_name="Дата рождения")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата регистрации")
    
    class Meta:
        verbose_name = "Профиль пользователя"
        verbose_name_plural = "Профили пользователей"
    
    def __str__(self):
        return f"Профиль {self.user.username}"
    
    @property
    def age(self):
        if self.birth_date:
            today = timezone.now().date()
            return today.year - self.birth_date.year - (
                (today.month, today.day) < (self.birth_date.month, self.birth_date.day)
            )
        return None

class Event(models.Model):
    EVENT_TYPES = [
        ('training', '🏃 Тренировка'),
        ('competition', '🏆 Соревнование'),
        ('meetup', '👥 Встреча'),
        ('workshop', '🎓 Мастер-класс'),
    ]
    
    title = models.CharField(max_length=200, verbose_name="Название события")
    description = models.TextField(verbose_name="Описание")
    event_type = models.CharField(max_length=20, choices=EVENT_TYPES, default='meetup', verbose_name="Тип события")
    skatepark = models.ForeignKey(Skatepark, on_delete=models.CASCADE, verbose_name="Скейт-парк")
    organizer = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Организатор")
    start_date = models.DateTimeField(verbose_name="Дата начала")
    end_date = models.DateTimeField(verbose_name="Дата окончания")
    poster = models.ImageField(upload_to='events/', blank=True, null=True, verbose_name="Постер")
    max_participants = models.IntegerField(null=True, blank=True, verbose_name="Макс. участников")
    is_featured = models.BooleanField(default=False, verbose_name="Рекомендуемое")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    
    participants = models.ManyToManyField(
        User,
        through='EventParticipation',
        through_fields=('event', 'user'),
        related_name='events_participated',
        verbose_name="Участники"
    )
    
    class Meta:
        verbose_name = "Событие"
        verbose_name_plural = "События"
        ordering = ['-start_date']
    
    def __str__(self):
        return f"{self.title} - {self.skatepark.name}"
    
    def get_absolute_url(self):
        return reverse('event_detail', kwargs={'pk': self.pk})
    
    def is_upcoming(self):
        return self.start_date > timezone.now()
    
    def participant_count(self):
        return self.participants.count()

class EventParticipation(models.Model):
    STATUS_CHOICES = [
        ('registered', 'Зарегистрирован'),
        ('attended', 'Присутствовал'),
        ('cancelled', 'Отменил'),
    ]
    
    event = models.ForeignKey(Event, on_delete=models.CASCADE, verbose_name="Событие")
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Пользователь")
    registered_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата регистрации")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='registered', verbose_name="Статус")
    notes = models.TextField(blank=True, verbose_name="Заметки")
    
    class Meta:
        unique_together = ['event', 'user']
        verbose_name = "Участие в событии"
        verbose_name_plural = "Участия в событиях"
    
    def __str__(self):
        return f"{self.user.username} - {self.event.title} ({self.status})"

class Post(models.Model):
    POST_TYPES = [
        ('trick', '🛹 Трюк'),
        ('question', '❓ Вопрос'),
        ('news', '📰 Новость'),
        ('video', '🎥 Видео'),
    ]
    
    title = models.CharField(max_length=200, verbose_name="Заголовок")
    content = models.TextField(verbose_name="Содержание")
    post_type = models.CharField(max_length=20, choices=POST_TYPES, verbose_name="Тип поста")
    author = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Автор")
    skatepark = models.ForeignKey(Skatepark, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Связанный парк")
    image = models.ImageField(upload_to=post_image_path, null=True, blank=True, verbose_name="Изображение")
    video_url = models.URLField(blank=True, verbose_name="Ссылка на видео")
    video_file = models.FileField(upload_to=post_image_path, null=True, blank=True, verbose_name="Видео файл")
    likes_count = models.IntegerField(default=0, verbose_name="Лайки")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")
    
    class Meta:
        verbose_name = "Пост"
        verbose_name_plural = "Посты"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} by {self.author.username}"
    
    def is_new(self):
        return (timezone.now() - self.created_at).days < 1
    
    def reading_time(self):
        words_per_minute = 200
        word_count = len(self.content.split())
        return max(1, round(word_count / words_per_minute))

class Review(models.Model):
    skatepark = models.ForeignKey(Skatepark, on_delete=models.CASCADE, related_name='reviews', verbose_name="Скейт-парк")
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='authored_reviews', verbose_name="Автор")
    rating = models.IntegerField(choices=[(i, i) for i in range(1, 6)], verbose_name="Рейтинг")
    text = models.TextField(verbose_name="Текст отзыва")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    
    class Meta:
        verbose_name = "Отзыв"
        verbose_name_plural = "Отзывы"
        unique_together = ['skatepark', 'author']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Отзыв {self.author} на {self.skatepark} - {self.rating}⭐"

class Friendship(models.Model):
    from_user = models.ForeignKey(User, related_name='friendship_requests_sent', on_delete=models.CASCADE, verbose_name="От пользователя")
    to_user = models.ForeignKey(User, related_name='friendship_requests_received', on_delete=models.CASCADE, verbose_name="К пользователю")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата запроса")
    is_accepted = models.BooleanField(default=False, verbose_name="Принято")
    
    class Meta:
        verbose_name = "Дружба"
        verbose_name_plural = "Дружбы"
        unique_together = ['from_user', 'to_user']
    
    def __str__(self):
        status = "принята" if self.is_accepted else "ожидание"
        return f"Дружба {self.from_user} -> {self.to_user} ({status})"

class FavoritePark(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Пользователь")
    skatepark = models.ForeignKey(Skatepark, on_delete=models.CASCADE, verbose_name="Скейт-парк")
    added_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата добавления")
    
    class Meta:
        verbose_name = "Избранный парк"
        verbose_name_plural = "Избранные парки"
        unique_together = ['user', 'skatepark']
    
    def __str__(self):
        return f"{self.user.username} - {self.skatepark.name}"

class UserRole(models.Model):
    """Расширенная модель ролей пользователей"""
    ROLE_CHOICES = [
        ('user', 'Обычный пользователь'),
        ('moderator', 'Модератор'),
        ('admin', 'Администратор'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='role')
    role_type = models.CharField(max_length=20, choices=ROLE_CHOICES, default='user')
    permissions_granted = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        verbose_name = "Роль пользователя"
        verbose_name_plural = "Роли пользователей"
    
    def __str__(self):
        return f"{self.user.username} - {self.get_role_type_display()}"
    
    def is_moderator(self):
        return self.role_type in ['moderator', 'admin']
    
    def is_admin(self):
        return self.role_type == 'admin'