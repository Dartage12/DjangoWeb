from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from skateapp.models import *
from django.utils import timezone
from datetime import timedelta
import random

class Command(BaseCommand):
    help = 'Наполнение базы данных тестовыми данными'

    def handle(self, *args, **options):
        # Очистка существующих данных (опционально)
        User.objects.filter(username__startswith='skater').delete()
        Skatepark.objects.all().delete()
        SkillLevel.objects.all().delete()

        # Создание уровней навыков
        skill_levels = [
            SkillLevel.objects.create(name='Новичок', description='Только начинаю кататься', order=1),
            SkillLevel.objects.create(name='Любитель', description='Регулярно катаюсь', order=2),
            SkillLevel.objects.create(name='Продвинутый', description='Опытный райдер', order=3),
            SkillLevel.objects.create(name='Профессионал', description='Участвую в соревнованиях', order=4),
        ]

        # Создание пользователей
        users = []
        for i in range(10):
            user = User.objects.create_user(
                username=f'skater{i}',
                email=f'skater{i}@example.com',
                password='password123'
            )
            users.append(user)

        # Создание профилей пользователей
        for user in users:
            UserProfile.objects.create(
                user=user,
                skill_level=random.choice(skill_levels),
                bio=f'Привет! Я {user.username}, люблю кататься на скейте!'
            )

        # СОЗДАНИЕ РОЛЕЙ ПОЛЬЗОВАТЕЛЕЙ - ДОБАВЬ ЭТОТ БЛОК
        from skateapp.models import UserRole
        
        # Назначаем роли
        UserRole.objects.create(user=users[0], role_type='admin')  # Первый пользователь - админ
        UserRole.objects.create(user=users[1], role_type='moderator')  # Второй - модератор
        for user in users[2:]:
            UserRole.objects.create(user=user, role_type='user')  # Остальные - обычные

        # Создание скейт-парков
        parks_data = [
            {'name': 'Сквер Громова', 'city': 'Москва'},
            {'name': 'Парк Победы', 'city': 'Санкт-Петербург'},
            {'name': 'Адреналин Парк', 'city': 'Москва'},
            {'name': 'Экстрим Зона', 'city': 'Казань'},
            {'name': 'Скейт Плаза', 'city': 'Екатеринбург'},
            {'name': 'Радикал Парк', 'city': 'Новосибирск'},
            {'name': 'Гринвич', 'city': 'Москва'},
            {'name': 'Фристайл Арена', 'city': 'Краснодар'},
            {'name': 'Олли Ленд', 'city': 'Владивосток'},
            {'name': 'Трюковая Площадка', 'city': 'Ростов-на-Дону'},
        ]
        
        parks = []
        for data in parks_data:
            park = Skatepark.objects.create(
                name=data['name'],
                city=data['city'],
                address=f'{data["city"]}, ул. Примерная, д. {random.randint(1, 100)}',
                description=f'Отличный скейт-парк в {data["city"]} с разнообразными препятствиями и рампой.',
                is_featured=random.choice([True, False])
            )
            parks.append(park)

        # Создание событий
        event_types = ['training', 'competition', 'meetup', 'workshop']
        for i in range(15):
            event = Event.objects.create(
                title=f'Событие {i+1} - {random.choice(["Еженедельная встреча", "Соревнования", "Мастер-класс"])}',
                description=f'Интересное событие для скейтеров всех уровней. {i+1}',
                event_type=random.choice(event_types),
                skatepark=random.choice(parks),
                organizer=random.choice(users),
                start_date=timezone.now() + timedelta(days=random.randint(1, 30)),
                end_date=timezone.now() + timedelta(days=random.randint(31, 60)),
                is_featured=random.choice([True, False])
            )
            
            # Добавляем участников
            participants = random.sample(users, random.randint(1, 5))
            for participant in participants:
                EventParticipation.objects.create(
                    event=event,
                    user=participant,
                    status=random.choice(['registered', 'attended'])
                )

        # Создание постов
        post_types = ['trick', 'question', 'news', 'video']
        for i in range(20):
            Post.objects.create(
                title=f'Пост {i+1}: {random.choice(["Новый трюк", "Вопрос", "Новости", "Видео"])}',
                content=f'Содержание поста {i+1}. Интересная информация для сообщества скейтеров.',
                post_type=random.choice(post_types),
                author=random.choice(users),
                skatepark=random.choice(parks) if random.random() > 0.3 else None,
                likes_count=random.randint(0, 50)
            )

        # Создание отзывов - ИСПРАВЛЕННАЯ ЧАСТЬ
        for park in parks:
            available_users = users.copy()
            num_reviews = random.randint(2, min(5, len(available_users)))
            review_users = random.sample(available_users, num_reviews)
            
            for user in review_users:
                if not Review.objects.filter(skatepark=park, author=user).exists():
                    Review.objects.create(
                        skatepark=park,
                        author=user,
                        rating=random.randint(3, 5),
                        text=f'Отличный парк! {random.choice(["Очень понравилось", "Буду приходить еще", "Рекомендую"])}'
                    )

        # Обновляем рейтинги парков
        for park in parks:
            avg_rating = park.average_rating()
            if avg_rating:
                park.rating = avg_rating
                park.save()

        # Создание избранных парков
        for user in users[:5]:
            favorite_parks = random.sample(parks, random.randint(1, 3))
            for park in favorite_parks:
                FavoritePark.objects.create(user=user, skatepark=park)

        self.stdout.write(self.style.SUCCESS('✅ База данных успешно наполнена тестовыми данными!'))
        self.stdout.write(self.style.SUCCESS(f'📊 Создано: {len(users)} пользователей, {len(parks)} парков, {Event.objects.count()} событий, {Post.objects.count()} постов'))
        self.stdout.write(self.style.SUCCESS('👥 Роли пользователей: 1 админ, 1 модератор, 8 обычных пользователей'))