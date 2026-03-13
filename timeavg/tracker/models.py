# -*- coding: utf-8 -*-
from django.contrib.auth.models import AbstractUser
from django.db import models


RANK_BRACKETS = [
    (0,    1000,  'Рекрут',    'herald'),
    (1000, 2000,  'Страж',     'guardian'),
    (2000, 3000,  'Рыцарь',    'crusader'),
    (3000, 4000,  'Герой',     'archon'),
    (4000, 5000,  'Легенда',   'legend'),
    (5000, 6000,  'Властелин', 'ancient'),
    (6000, 8000,  'Божество',  'divine'),
    (8000, 99999, 'Титан',     'immortal'),
]

# Exact Dota 2 MMR thresholds (from official table)
_RANK_STAR_TABLE = [
    (0,    'Рекрут',    'herald',   1),
    (150,  'Рекрут',    'herald',   2),
    (300,  'Рекрут',    'herald',   3),
    (460,  'Рекрут',    'herald',   4),
    (610,  'Рекрут',    'herald',   5),
    (770,  'Страж',     'guardian', 1),
    (920,  'Страж',     'guardian', 2),
    (1080, 'Страж',     'guardian', 3),
    (1230, 'Страж',     'guardian', 4),
    (1400, 'Страж',     'guardian', 5),
    (1540, 'Рыцарь',    'crusader', 1),
    (1700, 'Рыцарь',    'crusader', 2),
    (1850, 'Рыцарь',    'crusader', 3),
    (2000, 'Рыцарь',    'crusader', 4),
    (2150, 'Рыцарь',    'crusader', 5),
    (2310, 'Герой',     'archon',   1),
    (2450, 'Герой',     'archon',   2),
    (2610, 'Герой',     'archon',   3),
    (2770, 'Герой',     'archon',   4),
    (2930, 'Герой',     'archon',   5),
    (3080, 'Легенда',   'legend',   1),
    (3230, 'Легенда',   'legend',   2),
    (3390, 'Легенда',   'legend',   3),
    (3540, 'Легенда',   'legend',   4),
    (3700, 'Легенда',   'legend',   5),
    (3850, 'Властелин', 'ancient',  1),
    (4000, 'Властелин', 'ancient',  2),
    (4150, 'Властелин', 'ancient',  3),
    (4300, 'Властелин', 'ancient',  4),
    (4460, 'Властелин', 'ancient',  5),
    (4620, 'Божество',  'divine',   1),
    (4820, 'Божество',  'divine',   2),
    (5020, 'Божество',  'divine',   3),
    (5220, 'Божество',  'divine',   4),
    (5420, 'Божество',  'divine',   5),
    (5900, 'Титан',     'immortal', 0),
]


def get_rank(mmr):
    if mmr is None:
        return None, None
    for lo, hi, name, key in RANK_BRACKETS:
        if lo <= mmr < hi:
            return name, key
    return 'Титан', 'immortal'


def get_rank_detailed(mmr):
    """Returns (name, key, stars) using precise Dota 2 MMR thresholds."""
    if mmr is None:
        return None, None, 0
    result = (_RANK_STAR_TABLE[0][1], _RANK_STAR_TABLE[0][2], _RANK_STAR_TABLE[0][3])
    for row in _RANK_STAR_TABLE:
        if mmr >= row[0]:
            result = (row[1], row[2], row[3])
        else:
            break
    return result


class CustomUser(AbstractUser):
    avatar = models.FileField(upload_to='avatars/', null=True, blank=True)
    email = models.EmailField(blank=True)
    current_mmr = models.IntegerField(null=True, blank=True)
    current_behavior = models.IntegerField(null=True, blank=True)
    is_premium = models.BooleanField(default=False, verbose_name='Премиум')
    profile_bg = models.CharField(max_length=40, blank=True, default='', verbose_name='Фон профиля')
    nick_color = models.CharField(max_length=50, blank=True, default='', verbose_name='Цвет ника')
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def __str__(self):
        return f'@{self.username}'

    @property
    def rank_name(self):
        return get_rank_detailed(self.current_mmr)[0]

    @property
    def rank_key(self):
        return get_rank_detailed(self.current_mmr)[1]

    @property
    def rank_stars(self):
        _, _, stars = get_rank_detailed(self.current_mmr)
        return stars

    @property
    def nick_color_index(self):
        return (abs(hash(self.username)) % 8) + 1


ROLE_CHOICES = [
    ('carry', 'Керри'),
    ('mid', 'Мидер'),
    ('offlane', 'Офлейнер'),
    ('soft_support', 'Саппорт'),
    ('hard_support', 'Жёсткий сапп'),
]

BEHAVIOR_CATEGORY_CHOICES = [
    ('very_bad', 'Очень плохая (0–2400)'),
    ('bad', 'Плохая (2400–4800)'),
    ('medium', 'Средняя (4800–7200)'),
    ('good', 'Хорошая (7200–9600)'),
    ('perfect', 'Безупречная (9600–12000)'),
]


class SearchEntry(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='searches')
    mmr = models.IntegerField()
    rounded_mmr = models.IntegerField()
    behavior_score = models.IntegerField()
    roles = models.JSONField(default=list)
    local_time = models.TimeField()
    duration_seconds = models.IntegerField()
    is_party = models.BooleanField(default=False)

    party_size = models.IntegerField(null=True, blank=True)
    party_mmr_approx = models.IntegerField(null=True, blank=True)
    party_behavior_category = models.CharField(
        max_length=20, choices=BEHAVIOR_CATEGORY_CHOICES, null=True, blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Запись поиска'
        verbose_name_plural = 'Записи поиска'

    def __str__(self):
        return f'{self.user.username} — {self.duration_formatted} ({self.created_at.date()})'

    @property
    def duration_formatted(self):
        m = self.duration_seconds // 60
        s = self.duration_seconds % 60
        return f'{m}:{s:02d}'

    @property
    def roles_display(self):
        role_map = dict(ROLE_CHOICES)
        return ', '.join(role_map.get(r, r) for r in self.roles)

    @property
    def party_behavior_label(self):
        cat_map = dict(BEHAVIOR_CATEGORY_CHOICES)
        return cat_map.get(self.party_behavior_category, '—')


class News(models.Model):
    title = models.CharField(max_length=200)
    text = models.TextField()
    author = models.ForeignKey(
        CustomUser, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='news_posts'
    )
    is_user_post = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Новость'
        verbose_name_plural = 'Новости'

    def __str__(self):
        return self.title

    @property
    def category(self):
        if not self.is_user_post:
            return 'system'
        if self.author and self.author.is_staff:
            return 'admin'
        return 'user'

    @property
    def category_label(self):
        return {'system': 'Система', 'admin': 'Администратор', 'user': 'Участник'}[self.category]


class NewsLike(models.Model):
    user = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name='news_likes',
        verbose_name='Пользователь'
    )
    news = models.ForeignKey(
        News, on_delete=models.CASCADE, related_name='likes',
        verbose_name='Новость'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'news')
        verbose_name = 'Лайк'
        verbose_name_plural = 'Лайки'

    def __str__(self):
        return f'{self.user} лайкнул {self.news}'


class NewsComment(models.Model):
    user = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name='news_comments',
        verbose_name='Автор'
    )
    news = models.ForeignKey(
        News, on_delete=models.CASCADE, related_name='comments',
        verbose_name='Новость'
    )
    text = models.TextField(verbose_name='Текст')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']
        verbose_name = 'Комментарий'
        verbose_name_plural = 'Комментарии'

    def __str__(self):
        return f'{self.user} → {self.news}'


class DirectMessage(models.Model):
    sender = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name='sent_dms',
        verbose_name='Отправитель'
    )
    recipient = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name='received_dms',
        verbose_name='Получатель'
    )
    text = models.TextField(verbose_name='Текст', blank=True)
    image = models.ImageField(upload_to='dm_images/', null=True, blank=True, verbose_name='Изображение')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Время')
    read = models.BooleanField(default=False, verbose_name='Прочитано')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Сообщение'
        verbose_name_plural = 'Сообщения'

    def __str__(self):
        return f'{self.sender} → {self.recipient}'
