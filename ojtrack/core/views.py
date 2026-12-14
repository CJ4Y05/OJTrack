"""Views for OJTrack.

- Sign in, sign out and the first-sign-in password change.
- role_page(): every dashboard page. It checks that someone is signed in and has
  the right role (RA 10173: each role sees only its own pages), then builds the
  page's data from the database (pagedata.build_oj).
- The admin's small JSON endpoints: create an account, reset a password,
  add a program, save a program's settings.
"""
import json
import re
import secrets
from datetime import date

from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .models import Program, User
from .pagedata import account_row, build_oj, program_row

# each role's dashboard (the URL names in urls.py)
ROLE_HOME = {
    User.Role.STUDENT: 'student_dashboard',
    User.Role.SUPERVISOR: 'supervisor_dashboard',
    User.Role.COORDINATOR: 'coordinator_dashboard',
    User.Role.ADMIN: 'admin_dashboard',
}


def home_url(user):
    if user.must_change_password:
        return reverse('password_change')
    return reverse(ROLE_HOME.get(user.role, 'landing'))


# ---------- sign in and out ----------

def landing(request):
    """The public front page. Someone already signed in goes to their dashboard."""
    if request.user.is_authenticated:
        return redirect(home_url(request.user))
    return render(request, 'landing.html')


@require_POST
def sign_in(request):
    """The landing page's form sends username and password here (as JSON)."""
    data = json.loads(request.body or '{}')
    username = (data.get('username') or '').strip()
    password = data.get('password') or ''
    user = authenticate(request, username=username, password=password)
    if user is None:
        # one message for both cases, so nobody can find out which usernames exist
        return JsonResponse({'error': 'Wrong username or password.'}, status=400)
    login(request, user)
    return JsonResponse({'home': home_url(user), 'name': user.display_name, 'roleLabel': user.get_role_display()})


@require_POST
def sign_out(request):
    logout(request)
    return JsonResponse({'home': reverse('landing')})


@login_required
def password_change(request):
    """First sign-in: swap the admin's temporary password for your own."""
    form = PasswordChangeForm(request.user, request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        user.must_change_password = False
        user.save(update_fields=['must_change_password'])
        update_session_auth_hash(request, user)   # stay signed in with the new password
        return redirect(home_url(user))
    return render(request, 'password.html', {'form': form, 'first_time': request.user.must_change_password})


# ---------- the role pages ----------

def role_page(template_name, role):
    """Make a view that shows one page to one role only.

    Not signed in -> the landing page. Wrong role -> your own dashboard.
    """
    @login_required
    def view(request):
        user = request.user
        if user.must_change_password:
            return redirect('password_change')
        if user.role != role:
            return redirect(home_url(user))
        return render(request, template_name, {'oj': build_oj(user)})
    return view


# ---------- admin: accounts and programs (JSON) ----------

def admin_only(view):
    """Only a signed-in admin may call these."""
    @login_required
    def wrapped(request, *args, **kwargs):
        if request.user.role != User.Role.ADMIN:
            return JsonResponse({'error': 'Only the admin can do this.'}, status=403)
        return view(request, *args, **kwargs)
    return wrapped


def make_password():
    """Three groups of four, no look-alike characters: e.g. 'Kp7m-Qx4z-Ra9t'.
    `secrets` is Python's module for random values that are safe for passwords."""
    chars = 'abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789'
    while True:
        raw = ''.join(secrets.choice(chars) for _ in range(12))
        if re.search(r'[a-z]', raw) and re.search(r'[A-Z]', raw) and re.search(r'[2-9]', raw):
            return '-'.join(raw[i:i + 4] for i in range(0, 12, 4))


ROLE_BY_LABEL = {label: value for value, label in User.Role.choices}


@require_POST
@admin_only
def api_account_create(request):
    d = json.loads(request.body or '{}')
    name = (d.get('name') or '').strip()
    username = (d.get('user') or '').strip().lower()
    role = ROLE_BY_LABEL.get(d.get('role'))
    password = d.get('password') or ''
    errors = {}
    if not name:
        errors['n-name'] = 'Enter the full name.'
    if not re.fullmatch(r'[a-z0-9._-]{3,30}', username):
        errors['n-user'] = 'Use 3 to 30 letters, numbers, dots, dashes or underscores.'
    elif User.objects.filter(username=username).exists():
        errors['n-user'] = username + ' is already taken.'
    if role not in (User.Role.STUDENT, User.Role.SUPERVISOR, User.Role.COORDINATOR):
        errors['n-role'] = 'Choose a role.'
    if len(password) < 12:
        errors['n-pass'] = 'Make a new password.'

    program = supervisor = None
    if role == User.Role.STUDENT:
        program = Program.objects.filter(code=d.get('program')).first()
        supervisor = User.objects.filter(username=d.get('supervisor'), role=User.Role.SUPERVISOR, is_active=True).first()
        if not program:
            errors['n-program'] = 'Add a program first, in Programs.'
        if not supervisor:
            errors['n-sup'] = 'Create a host supervisor account first.'
    company = (d.get('company') or '').strip()
    if role == User.Role.SUPERVISOR and not company:
        errors['n-company'] = 'Enter the host office.'
    if errors:
        return JsonResponse({'errors': errors}, status=400)

    user = User(username=username, full_name=name, role=role, program=program, supervisor=supervisor,
                company=company if role == User.Role.SUPERVISOR else '', must_change_password=True)
    user.set_password(password)   # stored hashed, never as plain text
    user.save()
    return JsonResponse({'account': account_row(user)})


@require_POST
@admin_only
def api_account_reset(request, username):
    user = User.objects.filter(username=username).exclude(role=User.Role.ADMIN).first()
    if not user:
        return JsonResponse({'error': 'No such account.'}, status=404)
    password = make_password()
    user.set_password(password)
    user.must_change_password = True
    user.save()
    return JsonResponse({'user': user.username, 'name': user.display_name, 'password': password})


@require_POST
@admin_only
def api_account_delete(request, username):
    """Delete one account for good.

    What goes with it (set in models.py):
    - a student: their hours logs and uploads (CASCADE)
    - a host supervisor: their trainees keep their accounts, with no supervisor (SET_NULL)
    - a coordinator: their programs keep going, with no coordinator (SET_NULL), but a
      coordinator with review decisions on record cannot be deleted (PROTECT), because
      those decisions are the evidence for the AI accuracy figures.
    Admin accounts cannot be deleted here.
    """
    user = User.objects.filter(username=username).exclude(role=User.Role.ADMIN).first()
    if not user:
        return JsonResponse({'error': 'No such account.'}, status=404)
    if user.reviews.exists():
        return JsonResponse({'error': user.display_name + ' has review decisions on record, so the account '
                                      'cannot be deleted. Those decisions are needed for the AI accuracy figures.'}, status=400)
    name = user.display_name
    user.delete()
    return JsonResponse({'deleted': username, 'name': name})


def read_program_settings(d, errors):
    """Hours, lunch and dates from the Programs page; adds to `errors` if something is wrong."""
    try:
        hours = int(d.get('hours'))
    except (TypeError, ValueError):
        hours = 0
    if hours <= 0:
        errors['req-hrs'] = 'Required hours must be more than 0.'
    try:
        start = date.fromisoformat(d.get('start') or '')
        end = date.fromisoformat(d.get('end') or '')
        if end <= start:
            raise ValueError
    except ValueError:
        start = end = None
        errors['end'] = 'The end date must come after the start date.'
    lunch = d.get('lunch') if d.get('lunch') in (0, 30, 60) else 60
    return hours, lunch, start, end


@require_POST
@admin_only
def api_program_create(request):
    d = json.loads(request.body or '{}')
    name = (d.get('name') or '').strip()
    code = re.sub(r'[^A-Z0-9]', '', (d.get('code') or '').upper())[:10]
    coordinator = User.objects.filter(username=d.get('coordinator'), role=User.Role.COORDINATOR, is_active=True).first()
    errors = {}
    if not name:
        errors['p-name'] = 'Enter the program name.'
    if not code:
        errors['p-code'] = 'Enter a short code, like BSCS.'
    elif Program.objects.filter(code=code).exists():
        errors['p-code'] = code + ' already exists.'
    if not coordinator:
        errors['p-coord'] = 'Choose the coordinator for this program.'
    hours, lunch, start, end = read_program_settings(d, errors)
    if errors:
        return JsonResponse({'errors': errors}, status=400)
    program = Program.objects.create(code=code, name=name, coordinator=coordinator, required_hours=hours,
                                     lunch_minutes=lunch, start_date=start, end_date=end)
    return JsonResponse({'program': program_row(program)})


@require_POST
@admin_only
def api_program_update(request, code):
    program = Program.objects.filter(code=code).first()
    if not program:
        return JsonResponse({'error': 'No such program.'}, status=404)
    d = json.loads(request.body or '{}')
    errors = {}
    hours, lunch, start, end = read_program_settings(d, errors)
    coordinator = User.objects.filter(username=d.get('coordinator'), role=User.Role.COORDINATOR, is_active=True).first()
    if not coordinator:
        errors['d-coord'] = 'Choose the coordinator for this program.'
    if errors:
        return JsonResponse({'errors': errors}, status=400)
    with transaction.atomic():
        program.coordinator = coordinator
        program.required_hours, program.lunch_minutes = hours, lunch
        program.start_date, program.end_date = start, end
        program.save()
    return JsonResponse({'program': program_row(program)})


@require_POST
@admin_only
def api_program_delete(request, code):
    """Delete a program that has no students.

    A program with students cannot go (User.program is PROTECT in models.py): those
    students would lose their required hours and their coordinator.
    """
    program = Program.objects.filter(code=code).first()
    if not program:
        return JsonResponse({'error': 'No such program.'}, status=404)
    count = program.students.count()
    if count:
        return JsonResponse({'error': f'{program.code} still has {count} student{"s" if count > 1 else ""}. '
                                      'Delete their accounts first.'}, status=400)
    program.delete()
    return JsonResponse({'deleted': code})
