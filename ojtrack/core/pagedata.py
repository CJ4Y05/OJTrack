"""What each page knows: the `OJ` object the front end reads.

Before, static/js/data.js held made-up sample data. Now the view builds `OJ` here
from the database for the person who is signed in, and app_base.html puts it in
the page as JSON. The page scripts read it the same way as before.

Lists for features that are not built yet (uploads, the AI check, evaluation
forms) stay empty, so those pages show their "nothing yet" state.
"""
from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Max, Sum

from .models import HoursLog, Program, Requirement, Submission, User

# what a requirement says before anything is uploaded
EMPTY_NOTE = {
    'coc': 'Your host office issues this when you finish your hours',
}
# the weekly requirement is two files a week; each gets its own AI check and review
WEEKLY_FILES = [
    {'id': 'report', 'name': 'Weekly Report', 'checks': 'Name, week covered, tasks'},
    {'id': 'dtr', 'name': 'DTR', 'checks': 'Name, dates and times, supervisor signature field'},
]


def initials(name):
    """'Engr. Marco Dalisay' -> 'MD'"""
    words = [w for w in name.replace('.', '. ').split() if not w.endswith('.')]
    return ''.join(w[0] for w in words)[:2].upper() or '?'


def nice_date(d):
    """date(2027, 4, 30) -> 'Apr 30, 2027'"""
    return f"{d.strftime('%b')} {d.day}, {d.year}" if d else ''


def school_year(today):
    """The school year starts in August: Dec 2026 -> 'AY 2026-2027'."""
    start = today.year if today.month >= 8 else today.year - 1
    return f'AY {start}-{start + 1}'


def program_info(p):
    if not p:
        return None
    return {
        'code': p.code,
        'name': p.name,
        'college': 'College of Business and Information Technology',
        'term': school_year(date.today()),
        'requiredHours': p.required_hours,
        'lunchMinutes': p.lunch_minutes,
        'startDate': p.start_date.isoformat(),
        'endDate': nice_date(p.end_date),
        # Monday of Week 1
        'startWeek': (p.start_date - timedelta(days=p.start_date.weekday())).isoformat(),
    }


def num(x):
    """8.0 -> 8, 7.5 -> 7.5 (so pages show '8 hrs', not '8.0 hrs')"""
    x = round(float(x or 0), 1)
    return int(x) if x == int(x) else x


def confirmed_hours(student):
    total = student.hours_logs.filter(status=HoursLog.Status.CONFIRMED).aggregate(s=Sum('hours'))['s']
    return num(total or Decimal(0))


def approved_count(student):
    """How many of the 4 requirements are fully approved."""
    approved = Submission.objects.filter(student=student, status=Submission.Status.APPROVED)
    return approved.values('requirement').distinct().count()


def me_info(u):
    name = u.display_name
    first = [w for w in name.split() if not w.endswith('.')]
    info = {'name': name, 'firstName': first[0] if first else name, 'initials': initials(name),
            'role': u.role, 'roleLabel': u.get_role_display(),
            'username': u.username, 'company': u.company, 'position': u.position}
    if u.role == User.Role.STUDENT:
        sup = u.supervisor
        info['supervisorName'] = sup.display_name if sup else ''
        info['company'] = sup.company if sup else ''
        info['detail'] = ' · '.join(x for x in [u.program.code if u.program else '', info['company']] if x)
    elif u.role == User.Role.SUPERVISOR:
        info['detail'] = ' · '.join(x for x in [u.position, u.company] if x)
    elif u.role == User.Role.COORDINATOR:
        codes = ', '.join(u.programs_handled.values_list('code', flat=True))
        info['detail'] = 'OJT Coordinator' + (' · ' + codes if codes else '')
    else:
        info['detail'] = 'System administrator'
    return info


def requirements_for(student=None):
    """The 4 requirements, with this student's status on each (all 'missing' until uploads exist)."""
    rows = []
    for r in Requirement.objects.all():
        subs = Submission.objects.filter(student=student, requirement=r) if student else Submission.objects.none()
        if subs.filter(status=Submission.Status.APPROVED).exists():
            status, note = 'approved', 'Approved by your coordinator'
        elif subs.filter(status=Submission.Status.REVIEW).exists():
            status, note = 'review', 'With your coordinator'
        else:
            status, note = 'missing', EMPTY_NOTE.get(r.slug, 'Not uploaded yet')
        row = {'id': r.slug, 'name': r.name, 'checks': r.checks, 'status': status, 'ai': None, 'note': note}
        if r.slug == 'weekly':
            row['files'] = WEEKLY_FILES
        rows.append(row)
    return rows


def student_row(s):
    """One student, as the coordinator's folders and the supervisor's lists show them."""
    last = s.hours_logs.aggregate(d=Max('date'))['d']
    return {
        'id': s.username, 'name': s.display_name, 'initials': initials(s.display_name),
        'program': s.program.code if s.program else '',
        'required': s.program.required_hours if s.program else 0,
        'host': s.supervisor.company if s.supervisor else '',
        'coordinator': s.program.coordinator.display_name if s.program and s.program.coordinator else 'the OJT coordinator',
        'hrs': confirmed_hours(s),
        'pending': s.hours_logs.filter(status=HoursLog.Status.PENDING).count(),
        'reqs': f'{approved_count(s)} / {Requirement.objects.count()}',
        'lastTimeIn': last.isoformat() if last else None,
        'startWeek': program_info(s.program)['startWeek'] if s.program else None,
    }


def account_row(a):
    return {
        'name': a.display_name, 'user': a.username, 'role': a.get_role_display(),
        'status': 'Active' if a.is_active else 'Inactive',
        'last': nice_date(a.last_login.date()) if a.last_login else 'Never',
        'program': a.program.code if a.program else '',
        'supervisor': a.supervisor.username if a.supervisor else '',
        'company': a.company,
    }


def program_row(p):
    return {'code': p.code, 'name': p.name, 'coordinator': p.coordinator.username if p.coordinator else '',
            'hours': p.required_hours, 'lunch': p.lunch_minutes,
            'start': p.start_date.isoformat(), 'end': p.end_date.isoformat()}


def build_oj(u):
    today = date.today()
    oj = {
        'me': me_info(u),
        'today': today.isoformat(),
        'term': school_year(today),
        'program': None,
        'requirements': requirements_for(u if u.role == User.Role.STUDENT else None),
        'student': {'hoursDone': 0, 'hoursPending': 0, 'weekly': []},
        'hoursLog': [], 'trainees': [], 'pendingLogs': [], 'evaluations': [],
        'queue': [], 'students': [], 'uploads': [],
        'aiStats': {'accuracy': 0, 'precision': 0, 'recall': 0, 'f1': 0, 'reviewed': 0},
        'accountList': [], 'programs': [],
    }

    if u.role == User.Role.STUDENT:
        oj['program'] = program_info(u.program)
        pending = u.hours_logs.filter(status=HoursLog.Status.PENDING).aggregate(s=Sum('hours'))['s']
        monday = today - timedelta(days=today.weekday())
        week = {l.date: num(l.hours) for l in u.hours_logs.filter(date__gte=monday)}
        done = confirmed_hours(u)
        need = u.program.required_hours if u.program else 0
        reqs = oj['requirements']
        oj['student'] = {
            'hoursDone': done,
            'hoursPending': num(pending),
            'pendingEntries': u.hours_logs.filter(status=HoursLog.Status.PENDING).count(),
            'hoursLeft': num(max(need - done, 0)),
            'pct': min(100, round(done / need * 100)) if need else 0,
            'daysLeft': int(-(-max(need - done, 0) // 8)),          # 8-hour days, rounded up
            'approved': sum(r['status'] == 'approved' for r in reqs),
            'inReview': sum(r['status'] == 'review' for r in reqs),
            'flagged': 0,
            'weekly': [{'d': (monday + timedelta(days=i)).strftime('%a'), 'h': week.get(monday + timedelta(days=i), 0)}
                       for i in range(6)],
        }

    elif u.role == User.Role.SUPERVISOR:
        # a supervisor's trainees = the students assigned to them
        oj['trainees'] = [student_row(s) for s in u.trainees.filter(role=User.Role.STUDENT, is_active=True)]

    elif u.role == User.Role.COORDINATOR:
        # a coordinator's students = the students in the programs they handle
        handled = u.programs_handled.all()
        oj['program'] = program_info(handled.first())
        students = User.objects.filter(role=User.Role.STUDENT, is_active=True, program__in=handled)
        oj['students'] = [student_row(s) for s in students.select_related('program', 'supervisor')]

    elif u.role == User.Role.ADMIN:
        oj['accountList'] = [account_row(a) for a in User.objects.exclude(role=User.Role.ADMIN)
                             .select_related('program', 'supervisor').order_by('-date_joined')]
        oj['programs'] = [program_row(p) for p in Program.objects.select_related('coordinator')]

    return oj
