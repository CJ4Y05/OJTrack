"""Views for OJTrack.

- Sign in, sign out and the first-sign-in password change.
- role_page(): every dashboard page. It checks that someone is signed in and has
  the right role (RA 10173: each role sees only its own pages), then builds the
  page's data from the database (pagedata.build_oj).
- The admin's small JSON endpoints: create an account, reset a password,
  add a program, save a program's settings.
- Requirement uploads: a student sends one or more files (upload_requirement)
  or takes back one still waiting (remove_submission), and the student or their
  coordinator opens a file (submission_file).
"""
import json
import mimetypes
import re
import secrets
from datetime import date

from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.db import transaction
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .models import Program, Requirement, Submission, User
from .pagedata import KIND_REQUIREMENT, account_row, build_oj, program_row, requirements_for, upload_row, weeks_of
from .search import run_search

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


# ---------- search (every role; each searches only what it may see, see search.py) ----------

@login_required
def search_page(request):
    """The search page. /search/?q=andrea&type=documents opens with those results."""
    user = request.user
    if user.must_change_password:
        return redirect('password_change')
    oj = build_oj(user)
    oj['search'] = run_search(user, request.GET.get('q', ''), request.GET.get('type', 'all'))
    return render(request, 'search.html', {'oj': oj})


@login_required
def search_results(request):
    """The same results as JSON, so the page can update while the person types."""
    if request.user.must_change_password:
        return JsonResponse({'error': 'Change your password first.'}, status=403)
    return JsonResponse(run_search(request.user, request.GET.get('q', ''), request.GET.get('type', 'all')))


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
    # the database rows go with the account (CASCADE), but the files on disk must be removed by hand
    for sub in user.submissions.all():
        sub.file.delete(save=False)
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


# ---------- requirement uploads (iteration 3) ----------

MAX_UPLOAD = 10 * 1024 * 1024          # 10 MB
# the first bytes of each allowed file type, so a renamed .exe is not accepted as a .pdf
FILE_START = {'pdf': [b'%PDF'], 'png': [b'\x89PNG'], 'jpg': [b'\xff\xd8\xff'], 'jpeg': [b'\xff\xd8\xff']}


MAX_FILES = 20                         # files in one send


def check_file(upload):
    """What is wrong with one uploaded file, or '' when it is fine."""
    ext = upload.name.rsplit('.', 1)[-1].lower() if '.' in upload.name else ''
    if ext not in FILE_START:
        return upload.name + ': use a PDF, JPG or PNG file.'
    if upload.size > MAX_UPLOAD:
        return upload.name + ' is bigger than 10 MB.'
    head = upload.read(8)
    upload.seek(0)
    if not any(head.startswith(start) for start in FILE_START[ext]):
        return upload.name + ' is not a real ' + ext.upper() + '. Save it again as PDF, JPG or PNG.'
    return ''


def student_lists(student):
    """The student's requirements and uploads, sent back so the page can redraw without reloading."""
    return {'requirements': requirements_for(student),
            'uploads': [upload_row(x) for x in student.submissions.select_related('student', 'ai_validation')]}


@require_POST
@login_required
def upload_requirement(request):
    """A student uploads one or more files for one requirement: their CV, a week's
    Weekly Report or DTR, the Final Report or the Certificate of Completion.

    A requirement can be several files (for example the daily pages and photos of a
    weekly report). Each file becomes its own Submission, so each one gets its own
    AI check and its own coordinator review, and the ERD stays at 7 tables.

    The files wait for the coordinator. The AI pre-check (iteration 4) will only
    flag them; it never approves or rejects.
    """
    student = request.user
    if student.role != User.Role.STUDENT:
        return JsonResponse({'error': 'Only students upload requirements.'}, status=403)

    kind = request.POST.get('kind')
    uploads = request.FILES.getlist('files')
    errors = {}
    if kind not in KIND_REQUIREMENT:
        errors['kind'] = 'Choose which requirement this is.'

    week = None
    if kind in ('weekly_report', 'dtr'):
        try:
            week = int(request.POST.get('week'))
        except (TypeError, ValueError):
            week = 0
        if not 1 <= week <= weeks_of(student)['current']:
            errors['week'] = 'Choose one of the weeks in the list.'

    if not uploads:
        errors['file'] = 'Choose at least one file.'
    elif len(uploads) > MAX_FILES:
        errors['file'] = f'Send at most {MAX_FILES} files at a time.'
    else:
        # every file must be fine; if one is not, none are saved
        problems = [p for p in (check_file(u) for u in uploads) if p]
        if problems:
            errors['file'] = ' '.join(problems)
    if errors:
        return JsonResponse({'errors': errors}, status=400)

    if Submission.objects.filter(student=student, kind=kind, week=week, status=Submission.Status.APPROVED).exists():
        return JsonResponse({'errors': {'kind': 'Your coordinator already approved this one.'}}, status=400)

    requirement = Requirement.objects.get(slug=KIND_REQUIREMENT[kind])
    # all files or none: if saving one fails, the database forgets the others too
    with transaction.atomic():
        # models.submission_path saves each one under a random name in the student's own folder
        subs = [Submission.objects.create(student=student, requirement=requirement, kind=kind, week=week,
                                          file=u, original_name=u.name[-150:]) for u in uploads]
    return JsonResponse({'added': [upload_row(s) for s in subs], **student_lists(student)})


@require_POST
@login_required
def remove_submission(request, pk):
    """A student takes back one of their own files, while it still waits for the coordinator.
    Approved and returned files stay, so the coordinator's decisions are kept."""
    sub = Submission.objects.filter(pk=pk, student=request.user).first()
    if not sub:
        raise Http404
    if sub.status != Submission.Status.REVIEW:
        return JsonResponse({'error': 'Only a file still waiting for your coordinator can be removed.'}, status=400)
    sub.file.delete(save=False)
    sub.delete()
    return JsonResponse(student_lists(request.user))


@login_required
def submission_file(request, pk):
    """Open one uploaded file. Only the student who sent it and the coordinator
    of their program may see it (RA 10173). Everyone else gets "not found"."""
    sub = Submission.objects.select_related('student__program').filter(pk=pk).first()
    user = request.user
    allowed = sub and (
        sub.student_id == user.id or
        (user.role == User.Role.COORDINATOR and sub.student.program and sub.student.program.coordinator_id == user.id)
    )
    if not allowed:
        raise Http404
    kind = mimetypes.guess_type(sub.file.name)[0] or 'application/octet-stream'
    return FileResponse(sub.file.open('rb'), content_type=kind, filename=sub.original_name or None)
