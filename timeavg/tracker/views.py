# -*- coding: utf-8 -*-
import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from .models import CustomUser, SearchEntry, News, NewsLike, NewsComment, DirectMessage, ROLE_CHOICES, RANK_BRACKETS
from .forms import (
    RegisterForm, LoginForm, AvatarForm, ProfileEditForm,
    UserNewsForm, SearchEntryForm, ProfileCustomizeForm,
)


def _round_mmr(mmr):
    return round(mmr / 10) * 10


def _round_party_mmr(mmr):
    return round(mmr / 100) * 100


MILESTONES = {
    1: ('Первый поиск добавлен', 'Первая запись о поиске игры появилась в базе. Начало!'),
    10: ('10 поисков в базе', 'В базе 10 записей. Статистика начинает формироваться!'),
    30: ('30 поисков в базе', '30 записей — уже можно делать выводы!'),
    50: ('50 поисков в базе', 'Полсотни записей. Статистика становится точнее.'),
    100: ('100 поисков в базе', 'Сотня записей — серьёзная статистика.'),
    200: ('200 поисков в базе', '200 записей — сервис растёт!'),
    500: ('500 поисков в базе', 'Пятьсот записей! Впечатляет.'),
    1000: ('1000 поисков в базе', 'Тысяча записей! Огромная база.'),
}


def _check_milestones(count):
    if count in MILESTONES:
        title, text = MILESTONES[count]
        News.objects.create(title=title, text=text)


def _fmt(seconds):
    return f'{int(seconds) // 60}:{int(seconds) % 60:02d}'


def _build_stats(entries):
    total = len(entries)
    if total == 0:
        return {}

    avg_dur = sum(e.duration_seconds for e in entries) / total

    # By role
    role_stats = {}
    for key, label in ROLE_CHOICES:
        subset = [e for e in entries if key in e.roles]
        if subset:
            avg = sum(e.duration_seconds for e in subset) / len(subset)
            role_stats[label] = {'avg': avg, 'avg_fmt': _fmt(avg), 'count': len(subset)}

    # By MMR bracket
    mmr_brackets = [(lo, hi, name) for lo, hi, name, _ in RANK_BRACKETS]
    mmr_stats = []
    for lo, hi, label in mmr_brackets:
        subset = [e for e in entries if lo <= e.rounded_mmr < hi]
        if subset:
            avg = sum(e.duration_seconds for e in subset) / len(subset)
            mmr_stats.append({'label': label, 'avg': avg, 'avg_fmt': _fmt(avg), 'count': len(subset)})

    # By behavior
    beh_brackets = [
        (0,     2400,  'Очень плохая'),
        (2400,  4800,  'Плохая'),
        (4800,  7200,  'Средняя'),
        (7200,  9600,  'Хорошая'),
        (9600,  12001, 'Безупречная'),
    ]
    behavior_stats = []
    for lo, hi, label in beh_brackets:
        subset = [e for e in entries if lo <= e.behavior_score < hi]
        if subset:
            avg = sum(e.duration_seconds for e in subset) / len(subset)
            behavior_stats.append({'label': label, 'avg': avg, 'avg_fmt': _fmt(avg), 'count': len(subset)})

    # By hour
    hour_buckets = {}
    for e in entries:
        h = e.local_time.hour
        hour_buckets.setdefault(h, []).append(e.duration_seconds)
    hour_data = []
    for h in range(24):
        if h in hour_buckets:
            avg = sum(hour_buckets[h]) / len(hour_buckets[h])
            hour_data.append({'hour': h, 'avg': avg, 'count': len(hour_buckets[h])})
        else:
            hour_data.append({'hour': h, 'avg': 0, 'count': 0})

    active_hours = [(hd['hour'], hd['avg']) for hd in hour_data if hd['count'] > 0]
    best_hour = min(active_hours, key=lambda x: x[1]) if len(active_hours) > 1 else None
    worst_hour = max(active_hours, key=lambda x: x[1]) if len(active_hours) > 1 else None

    return {
        'avg_dur': avg_dur,
        'avg_fmt': _fmt(avg_dur),
        'min_fmt': _fmt(min(e.duration_seconds for e in entries)),
        'max_fmt': _fmt(max(e.duration_seconds for e in entries)),
        'role_stats': role_stats,
        'mmr_stats': mmr_stats,
        'behavior_stats': behavior_stats,
        'hour_data': hour_data,
        'best_hour': best_hour[0] if best_hour else None,
        'best_hour_fmt': _fmt(best_hour[1]) if best_hour else None,
        'worst_hour': worst_hour[0] if worst_hour else None,
        'worst_hour_fmt': _fmt(worst_hour[1]) if worst_hour else None,
    }


# ─── Views ────────────────────────────────────────────────────────────────────

def home(request):
    entries = list(SearchEntry.objects.select_related('user').all())
    total_count = len(entries)
    user_count = CustomUser.objects.count()

    stats = _build_stats(entries)
    recent = entries[:10]

    role_labels = list(stats.get('role_stats', {}).keys())
    role_data = [stats['role_stats'][r]['avg'] / 60 for r in role_labels]

    mmr_stats = stats.get('mmr_stats', [])
    beh_stats = stats.get('behavior_stats', [])
    hour_data = stats.get('hour_data', [{'hour': h, 'avg': 0} for h in range(24)])

    # Build bracket data for JS personalization widget
    mmr_bracket_data = []
    for lo, hi, name, key in RANK_BRACKETS:
        subset = [e for e in entries if lo <= e.rounded_mmr < hi]
        avg_sec = sum(e.duration_seconds for e in subset) / len(subset) if subset else None
        mmr_bracket_data.append({
            'lo': lo, 'hi': hi, 'name': name, 'key': key,
            'avg_sec': round(avg_sec, 1) if avg_sec is not None else None,
            'count': len(subset),
        })

    user_mmr = None
    user_behavior = None
    if request.user.is_authenticated:
        user_mmr = request.user.current_mmr
        user_behavior = request.user.current_behavior

    # Role stats for JS widget
    role_stats = stats.get('role_stats', {})
    role_stats_json = {
        key: round(role_stats[label]['avg'], 1) if label in role_stats else None
        for key, label in ROLE_CHOICES
    }

    ctx = {
        'total_count': total_count,
        'user_count': user_count,
        'stats': stats,
        'recent': recent,
        'chart_role_labels': json.dumps(role_labels),
        'chart_role_data': json.dumps([round(x, 2) for x in role_data]),
        'chart_mmr_labels': json.dumps([m['label'] for m in mmr_stats]),
        'chart_mmr_data': json.dumps([round(m['avg'] / 60, 2) for m in mmr_stats]),
        'chart_beh_labels': json.dumps([b['label'] for b in beh_stats]),
        'chart_beh_data': json.dumps([round(b['avg'] / 60, 2) for b in beh_stats]),
        'chart_hour_labels': json.dumps([f'{hd["hour"]:02d}:00' for hd in hour_data]),
        'chart_hour_data': json.dumps([round(hd['avg'] / 60, 2) for hd in hour_data]),
        'mmr_bracket_data': json.dumps(mmr_bracket_data),
        'user_mmr': user_mmr,
        'user_behavior': user_behavior,
        'user_authenticated': request.user.is_authenticated,
        'role_stats_json': json.dumps(role_stats_json),
        'role_choices_json': json.dumps([[k, v] for k, v in ROLE_CHOICES]),
        'role_choices': ROLE_CHOICES,
    }
    return render(request, 'tracker/home.html', ctx)


@login_required
def add_search(request):
    if request.method == 'POST':
        form = SearchEntryForm(request.POST)
        if form.is_valid():
            d = form.cleaned_data
            duration = d['duration_minutes'] * 60 + d['duration_seconds_field']
            entry = SearchEntry(
                user=request.user,
                mmr=d['mmr'],
                rounded_mmr=_round_mmr(d['mmr']),
                behavior_score=d['behavior_score'],
                roles=d['roles'],
                local_time=d['local_time'],
                duration_seconds=duration,
                is_party=d['is_party'],
            )
            if d['is_party']:
                entry.party_size = d['party_size']
                entry.party_mmr_approx = _round_party_mmr(d['party_mmr'])
                entry.party_behavior_category = d['party_behavior_category']
            entry.save()
            _check_milestones(SearchEntry.objects.count())
            messages.success(request, 'Запись успешно добавлена!')
            return redirect('home')
    else:
        form = SearchEntryForm()

    return render(request, 'tracker/add_search.html', {'form': form})


@login_required
def profile(request):
    user = request.user
    avatar_form = AvatarForm(instance=user)
    profile_form = ProfileEditForm(instance=user)
    news_form = UserNewsForm()
    customize_form = ProfileCustomizeForm(instance=user)
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'avatar':
            avatar_form = AvatarForm(request.POST, request.FILES, instance=user)
            if avatar_form.is_valid():
                avatar_form.save()
                messages.success(request, 'Аватарка обновлена!')
                return redirect('profile')
        elif action == 'stats':
            profile_form = ProfileEditForm(request.POST, instance=user)
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, 'Профиль обновлён!')
                return redirect('profile')
        elif action == 'news':
            news_form = UserNewsForm(request.POST)
            if news_form.is_valid():
                News.objects.create(
                    title=news_form.cleaned_data['title'],
                    text=news_form.cleaned_data['text'],
                    author=user,
                    is_user_post=True,
                )
                messages.success(request, 'Новость опубликована!')
                return redirect('news')
        elif action == 'customize':
            customize_form = ProfileCustomizeForm(request.POST, instance=user)
            if customize_form.is_valid():
                bg = customize_form.cleaned_data.get('profile_bg', '')
                if bg.startswith('premium-') and not user.is_premium:
                    customize_form.add_error('profile_bg', 'Только для премиум-пользователей')
                else:
                    customize_form.save()
                    messages.success(request, 'Профиль обновлён!')
                    return redirect('profile')
    searches = user.searches.all()
    nick_color_presets = [
        '#ec4899', '#a855f7', '#22c55e', '#3b82f6',
        '#f97316', '#f59e0b', '#ef4444', '#06b6d4',
        '#8b5cf6', '#10b981', '#f43f5e', '#ffffff',
    ]
    return render(request, 'tracker/profile.html', {
        'profile_user': user,
        'searches': searches,
        'avatar_form': avatar_form,
        'profile_form': profile_form,
        'news_form': news_form,
        'customize_form': customize_form,
        'nick_color_presets': nick_color_presets,
    })


@login_required
@require_POST
def save_profile_stats(request):
    try:
        data = json.loads(request.body)
        mmr = data.get('mmr')
        behavior = data.get('behavior')
        user = request.user
        if mmr is not None:
            user.current_mmr = int(mmr)
        if behavior is not None:
            user.current_behavior = int(behavior)
        user.save(update_fields=['current_mmr', 'current_behavior'])
        return JsonResponse({'ok': True})
    except Exception as e:
        return JsonResponse({'ok': False, 'error': str(e)}, status=400)


@login_required
def delete_search(request, pk):
    entry = get_object_or_404(SearchEntry, pk=pk, user=request.user)
    if request.method == 'POST':
        entry.delete()
        messages.success(request, 'Запись удалена.')
    return redirect('profile')


def news_list(request):
    sort = request.GET.get('sort', 'latest')
    category = request.GET.get('cat', '')
    qs = News.objects.select_related('author').prefetch_related('likes', 'comments')
    if category == 'system':
        qs = qs.filter(is_user_post=False)
    elif category == 'admin':
        qs = qs.filter(is_user_post=True, author__is_staff=True)
    elif category == 'user':
        qs = qs.filter(is_user_post=True, author__is_staff=False)
    if sort == 'popular':
        from django.db.models import Count
        qs = qs.annotate(like_count=Count('likes')).order_by('-like_count', '-created_at')
    else:
        qs = qs.order_by('-created_at')
    liked_ids = set()
    if request.user.is_authenticated:
        liked_ids = set(NewsLike.objects.filter(user=request.user).values_list('news_id', flat=True))
    return render(request, 'tracker/news.html', {
        'news': qs,
        'liked_ids': liked_ids,
        'sort': sort,
        'cat': category,
    })


def news_detail(request, pk):
    item = get_object_or_404(News.objects.select_related('author').prefetch_related('likes', 'comments__user'), pk=pk)
    liked = request.user.is_authenticated and NewsLike.objects.filter(user=request.user, news=item).exists()
    comment_error = None
    if request.method == 'POST' and request.user.is_authenticated:
        text = request.POST.get('comment_text', '').strip()
        if text:
            NewsComment.objects.create(user=request.user, news=item, text=text)
            return redirect('news_detail', pk=pk)
        else:
            comment_error = 'Комментарий не может быть пустым.'
    return render(request, 'tracker/news_detail.html', {
        'item': item,
        'liked': liked,
        'comment_error': comment_error,
    })


@login_required
@require_POST
def news_like(request, pk):
    news = get_object_or_404(News, pk=pk)
    obj, created = NewsLike.objects.get_or_create(user=request.user, news=news)
    if not created:
        obj.delete()
        liked = False
    else:
        liked = True
    count = news.likes.count()
    return JsonResponse({'liked': liked, 'count': count})


def staff_panel(request):
    if not request.user.is_authenticated or not request.user.is_staff:
        return redirect('home')
    users = CustomUser.objects.all().order_by('-date_joined')
    total_searches = SearchEntry.objects.count()
    total_news = News.objects.count()
    return render(request, 'tracker/staff.html', {
        'users': users,
        'total_searches': total_searches,
        'total_news': total_news,
    })


@login_required
@require_POST
def staff_toggle_premium(request, user_id):
    if not request.user.is_staff:
        return redirect('home')
    target = get_object_or_404(CustomUser, pk=user_id)
    target.is_premium = not target.is_premium
    fields = ['is_premium']
    if not target.is_premium:
        target.profile_bg = ''
        target.nick_color = ''
        fields += ['profile_bg', 'nick_color']
    target.save(update_fields=fields)
    status = 'выдан' if target.is_premium else 'снят'
    messages.success(request, f'Премиум {status} для @{target.username}.')
    return redirect('staff_panel')


def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Добро пожаловать, @{user.username}!')
            if CustomUser.objects.count() == 1:
                News.objects.create(
                    title='Первый пользователь зарегистрирован',
                    text=f'@{user.username} стал первым участником сервиса. Добро пожаловать!'
                )
            return redirect('home')
    else:
        form = RegisterForm()
    return render(request, 'tracker/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'С возвращением, @{user.username}!')
            return redirect('home')
    else:
        form = LoginForm()
    return render(request, 'tracker/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('home')


def public_profile(request, username):
    profile_user = get_object_or_404(CustomUser, username=username)
    searches = profile_user.searches.all()[:8]
    stats = _build_stats(list(profile_user.searches.all()))
    return render(request, 'tracker/public_profile.html', {
        'profile_user': profile_user,
        'searches': searches,
        'stats': stats,
    })


@login_required
def inbox(request):
    # Build conversation list: last message per unique partner
    from django.db.models import Q, Max
    all_dms = DirectMessage.objects.filter(
        Q(sender=request.user) | Q(recipient=request.user)
    ).select_related('sender', 'recipient').order_by('-created_at')

    seen_partners = set()
    conversations = []
    for dm in all_dms:
        partner = dm.recipient if dm.sender == request.user else dm.sender
        if partner.pk not in seen_partners:
            seen_partners.add(partner.pk)
            unread = DirectMessage.objects.filter(
                sender=partner, recipient=request.user, read=False
            ).count()
            conversations.append({'partner': partner, 'last': dm, 'unread': unread})

    return render(request, 'tracker/inbox.html', {'conversations': conversations})


@login_required
def conversation(request, username):
    partner = get_object_or_404(CustomUser, username=username)
    if partner == request.user:
        return redirect('inbox')
    # Mark messages from partner as read
    from django.db.models import Q
    DirectMessage.objects.filter(sender=partner, recipient=request.user, read=False).update(read=True)
    msgs = DirectMessage.objects.filter(
        Q(sender=request.user, recipient=partner) | Q(sender=partner, recipient=request.user)
    ).select_related('sender', 'recipient').order_by('created_at')
    return render(request, 'tracker/conversation.html', {'partner': partner, 'msgs': msgs})


@login_required
@require_POST
def send_message(request, username):
    partner = get_object_or_404(CustomUser, username=username)
    if partner == request.user:
        return JsonResponse({'ok': False, 'error': 'Cannot message yourself'}, status=400)
    text = request.POST.get('text', '').strip()
    image = request.FILES.get('image')
    if not text and not image:
        return JsonResponse({'ok': False, 'error': 'Empty message'}, status=400)
    dm = DirectMessage.objects.create(
        sender=request.user,
        recipient=partner,
        text=text,
        image=image if image else None,
    )
    return JsonResponse({
        'ok': True,
        'id': dm.pk,
        'text': dm.text,
        'image_url': dm.image.url if dm.image else None,
        'created_at': dm.created_at.strftime('%H:%M'),
        'sender': request.user.username,
    })


@login_required
def poll_messages(request, username):
    partner = get_object_or_404(CustomUser, username=username)
    from django.db.models import Q
    since_id = request.GET.get('since', 0)
    msgs = DirectMessage.objects.filter(
        Q(sender=request.user, recipient=partner) | Q(sender=partner, recipient=request.user),
        pk__gt=since_id,
    ).select_related('sender').order_by('created_at')
    # Mark incoming as read
    DirectMessage.objects.filter(sender=partner, recipient=request.user, read=False, pk__gt=since_id).update(read=True)
    data = []
    for m in msgs:
        data.append({
            'id': m.pk,
            'text': m.text,
            'image_url': m.image.url if m.image else None,
            'created_at': m.created_at.strftime('%H:%M'),
            'mine': m.sender == request.user,
        })
    return JsonResponse({'messages': data})


@login_required
def unread_count(request):
    count = DirectMessage.objects.filter(recipient=request.user, read=False).count()
    return JsonResponse({'count': count})


def find_user(request):
    if not request.user.is_authenticated:
        return JsonResponse({'users': []})
    q = request.GET.get('q', '').strip()
    if not q or len(q) < 2:
        return JsonResponse({'users': []})
    users = CustomUser.objects.filter(username__icontains=q).exclude(pk=request.user.pk)[:8]
    return JsonResponse({'users': [
        {
            'username': u.username,
            'initial': u.username[0].upper(),
            'color_index': u.nick_color_index,
            'is_premium': u.is_premium,
        }
        for u in users
    ]})
