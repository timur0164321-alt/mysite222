import random
import string
import datetime
from django.shortcuts import render, redirect
from django.template.loader import render_to_string
from django.urls import reverse
from django.contrib import messages
from django.conf import settings
from django.core.mail import send_mail, EmailMultiAlternatives
from django.contrib.auth import login as auth_login
from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.utils import timezone

from .forms import Step1Form, Step2Form, Step3Form

from accounts.models import User, RegistrationAttempt
from accounts.email_utils import send_unisender_email


def signup_step1(request):
    if request.user.is_authenticated:
        return redirect('/')

    if request.method == 'POST':
        form = Step1Form(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            email = form.cleaned_data['email']

            # Сохраняем в сессию для следующего шага
            request.session['signup_username'] = username
            request.session['signup_email'] = email

            return redirect('signup_password')
    else:
        form = Step1Form()

    return render(request, 'accounts/auth/signup/step1.html', {'form': form})


def signup_step2(request):
    if request.user.is_authenticated:
        return redirect('/')

    reg_id = request.session.get('reg_id')

    if not reg_id:
        messages.error(request, "Сначала введите имя пользователя и email")
        return redirect('signup')

    try:
        attempt = RegistrationAttempt.objects.get(id=reg_id)
    except RegistrationAttempt.DoesNotExist:
        messages.error(request, "Сессия истекла. Пожалуйста начните регистрацию заново")
        return redirect('signup')

    if attempt.is_expired():
        attempt.delete()
        request.session.pop('reg_id', None)
        messages.error(request, "Срок действия кода истёк. Пожалуйста начните регистрацию заново")
        return redirect('signup')

    if User.objects.filter(username__iexact=attempt.username).exists() or \
       User.objects.filter(email__iexact=attempt.email).exists():
        attempt.delete()
        request.session.pop('reg_id', None)
        messages.error(request, "Выбранные вами имя или email уже были заняты. Пожалуйста начните регистрацию заново")
        return redirect('signup')

    if request.method == 'POST':
        form = Step2Form(
            request.POST,
            session={ 'reg_code': attempt.code, 'reg_code_ts': attempt.created_at.timestamp() }
        )
        if form.is_valid():
            attempt.is_verified = True
            attempt.save(update_fields=['is_verified'])
            return redirect('signup_password')
    else:
        form = Step2Form(
            session={ 'reg_code': attempt.code, 'reg_code_ts': attempt.created_at.timestamp() }
        )

    return render(request, 'accounts/auth/signup/step2.html', {
        'form': form,
        'email': attempt.email
    })


def signup_step3(request):
    if request.user.is_authenticated:
        return redirect('/')

    username = request.session.get('signup_username')
    email = request.session.get('signup_email')

    if not username or not email:
        messages.error(request, "Сначала введите имя пользователя и email")
        return redirect('signup')

    if User.objects.filter(username__iexact=username).exists() or \
       User.objects.filter(email__iexact=email).exists():
        request.session.pop('signup_username', None)
        request.session.pop('signup_email', None)
        messages.error(request, "Выбранные вами имя или email уже были заняты. Пожалуйста начните регистрацию заново")
        return redirect('signup')

    if request.method == 'POST':
        form = Step3Form(request.POST)
        if form.is_valid():
            password = form.save()

            try:
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password
                )
            except IntegrityError:
                messages.error(request, "Не удалось завершить регистрацию: выбранные вами имя или email уже "
                                        "были заняты. Пожалуйста попробуйте ещё раз")
                return redirect('signup')

            request.session.pop('signup_username', None)
            request.session.pop('signup_email', None)

            messages.success(request, "Регистрация прошла успешно! Вы можете войти")
            return redirect('login')
    else:
        form = Step3Form()

    return render(request, 'accounts/auth/signup/step3.html', {
        'form': form
    })
