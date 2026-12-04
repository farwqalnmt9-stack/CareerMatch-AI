import os

from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from .models import Analysis
from .ai_review import ReviewUnavailable, review_resume
from .ml_matcher import model_available, predict_fit
from .skills import compare_skills


def context(request, **extra):
    return {'lang': request.session.get('site_lang', 'ar'), 'ai_enabled': bool(os.environ.get('OPENAI_API_KEY')), 'local_model_enabled': model_available(), **extra}


def language_switch(request, code):
    if code in ('ar', 'en'):
        request.session['site_lang'] = code
    destination = request.META.get('HTTP_REFERER', '/')
    if not url_has_allowed_host_and_scheme(destination, {request.get_host()}):
        destination = '/'
    return redirect(destination)

def home(request):
    return render(request, 'core/home.html', context(request))


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        return redirect('dashboard')
    return render(request, 'core/login.html', context(request, form=form))


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = UserCreationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect('dashboard')
    return render(request, 'core/register.html', context(request, form=form))


def logout_view(request):
    if request.method == 'POST':
        logout(request)
    return redirect('home')


@login_required
def dashboard(request):
    return render(request, 'core/dashboard.html', context(request, analyses=request.user.analyses.all()[:10], count=request.user.analyses.count()))


@login_required
def analyze(request):
    if request.method == 'POST':
        title = request.POST.get('job_title', '').strip()
        resume = request.POST.get('resume_text', '').strip()
        job = request.POST.get('job_text', '').strip()
        if not title or len(resume) < 80 or len(job) < 80:
            return render(request, 'core/analyze.html', context(request, error=True, title=title, resume=resume, job=job))
        score, matched, missing = compare_skills(resume, job)
        fit_label = predict_fit(title, resume, job)
        feedback = {}
        review_error = ""
        try:
            feedback = review_resume(title, resume, job, request.session.get('site_lang', 'ar'))
        except ReviewUnavailable as error:
            review_error = str(error)
        result = Analysis.objects.create(user=request.user, job_title=title[:160], resume_text=resume, job_text=job, score=score, fit_label=fit_label, matched=matched, missing=missing, ai_feedback=feedback)
        if review_error and review_error != "missing_api_key":
            request.session['review_error'] = True
        return redirect('analysis_detail', pk=result.pk)
    return render(request, 'core/analyze.html', context(request))


@login_required
def analysis_detail(request, pk):
    result = get_object_or_404(Analysis, pk=pk, user=request.user)
    return render(request, 'core/result.html', context(request, result=result, review_error=request.session.pop('review_error', False)))
