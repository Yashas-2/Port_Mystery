from django.shortcuts import render, redirect

def launch_screen_view(request):
    return render(request, 'accounts/launch_screen.html')
from .models import UserSettings
from .forms import RegisterForm, LoginForm, UserUpdateForm, UserSettingsForm
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView
from django.contrib.auth.decorators import login_required

class CustomLoginView(LoginView):
    form_class = LoginForm
    template_name = 'accounts/login.html'

def register_view(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Welcome! Your account was created.")
            return redirect("scanner:home")
    else:
        form = RegisterForm()
    return render(request, "accounts/register.html", {"form": form})

@login_required
def settings_view(request):
    user = request.user
    try:
        user_settings = user.settings
    except UserSettings.DoesNotExist:
        user_settings = UserSettings.objects.create(user=user)

    if request.method == 'POST':
        # We need to handle two separate forms
        user_form = UserUpdateForm(request.POST, instance=user) 
        settings_form = UserSettingsForm(request.POST, request.FILES, instance=user_settings)

        # Validate and save forms independently for better user experience
        user_form_valid = user_form.is_valid()
        settings_form_valid = settings_form.is_valid()

        if user_form_valid:
            user_form.save()
        if settings_form_valid:
            settings_form.save()
        if user_form_valid and settings_form_valid:
            messages.success(request, 'Your settings have been updated successfully.')
            return redirect('accounts:settings')
    else:
        user_form = UserUpdateForm(instance=user)
        settings_form = UserSettingsForm(instance=user_settings)
    
    context = {
        'user_form': user_form,
        'settings_form': settings_form
    }
    
    return render(request, 'accounts/settings.html', context)