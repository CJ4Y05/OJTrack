"""What each page knows: the `OJ` object the front end reads.

Before, static/js/data.js held made-up sample data. Now the view builds `OJ` here
from the database for the person who is signed in, and app_base.html puts it in
the page as JSON. The page scripts read it the same way as before.

Lists for features that are not built yet (the AI check, evaluation forms)
stay empty, so those pages show their "nothing yet" state.
"""
from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Max, Sum

from django.urls import reverse

from .models import HoursLog, Program, Requirement, Submission, User
from .weekly import week_dates, weekly_count

# what a requirement says before anything is uploaded
EMPTY_NOTE = {
    'coc': 'Your host office issues this when you finish your hours',
}
# the weekly requirement is two files a week; each gets its own AI check and review
WEEKLY_FILES = [
    {'id': 'weekly_report', 'name': 'Weekly Report', 'checks': 'Name, week covered, tasks'},
    {'id': 'dtr', 'name': 'DTR', 'checks': 'Name, dates and times, supervisor signature field'},
]
# which requirement each kind of file belongs to (Requirement.slug)
KIND_REQUIREMENT = {'cv': 'cv', 'weekly_report': 'weekly', 'dtr': 'weekly', 'final_report': 'final', 'coc': 'coc'}
# the kind of file for each requirement that is not weekly (each may still be several files)
SINGLE_KIND = {'cv': 'cv', 'final': 'final_report', 'coc': 'coc'}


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
        # Monday of Week 1 (the week of the program's first Friday, see weekly.py)
        'startWeek': week_dates(p, 1)[0].isoformat(),
    }


def num(x):
    """8.0 -> 8, 7.5 -> 7.5 (so pages show '8 hrs', not '8.0 hrs')"""
    x = round(float(x or 0), 1)
    return int(x) if x == int(x) else x


def confirmed_hours(student):
    total = student.hours_logs.filter(status=HoursLog.Status.CONFIRMED).aggregate(s=Sum('hours'))['s']
    return num(total or Decimal(0))


def last_time_in(student):
    return student.hours_logs.aggregate(d=Max('date'))['d']


def weeks_of(student, today=None):
    """The weekly count for one student (see weekly.py)."""
    return weekly_count(student.program, today or date.today(), confirmed_hours(student), last_time_in(student))


def approved_count(student):
    """How many of the 4 requirements are fully approved."""
    return sum(r['status'] == 'approved' for r in requirements_for(student))


def upload_row(sub):
    """One uploaded file, as the student's list and the coordinator's folders show it."""
    return {
        'id': sub.id, 'student': sub.student.display_name, 'req': KIND_REQUIREMENT[sub.kind],
        'kindId': sub.kind, 'kind': sub.get_kind_display(), 'week': sub.week,
        'name': sub.original_name or sub.file.name.rsplit('/', 1)[-1],
        'uploaded': nice_date(sub.uploaded_at.date()), 'status': sub.status,
        # the AI pre-check arrives with iteration 4; until then every file says "Not checked yet"
        'flag': sub.ai_validation.flag if hasattr(sub, 'ai_validation') else 'pending',
        'url': reverse('submission_file', args=[sub.id]),
    }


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


def weeks_uploaded(subs):
    """Week numbers that have both files (Weekly Report and DTR) uploaded and not returned."""
    have = {}
    for s in subs:
        if s.kind in ('weekly_report', 'dtr') and s.week and s.status != Submission.Status.RETURNED:
            have.setdefault(s.week, set()).add(s.kind)
    return sorted(w for w, kinds in have.items() if len(kinds) == 2)


def weekly_status(subs, weeks):
    """Status and note of the Weekly Report with DTR requirement.

    It is approved when every week of the whole OJT has both files approved.
    The note counts the weeks; it never mentions a day of the week, because
    requirements have no deadlines.
    """
    done = len(weeks_uploaded(subs))
    approved = {}
    for s in subs:
        if s.status == Submission.Status.APPROVED and s.week:
            approved.setdefault(s.week, set()).add(s.kind)
    all_approved = weeks['total'] and weeks['soFar'] == weeks['total'] and \
        all(len(approved.get(w, ())) == 2 for w in range(1, weeks['total'] + 1))
    note = f"{min(done, weeks['total'])} of {weeks['total']} weeks uploaded"
    if weeks['soFar']:
        note += f" · {weeks['soFar']} week{'s' if weeks['soFar'] > 1 else ''} so far"
    if all_approved:
        return 'approved', 'All weeks approved by your coordinator'
    if any(s.status == Submission.Status.REVIEW for s in subs):
        return 'review', note
    return 'missing', note if weeks['total'] else 'Not uploaded yet'


def requirements_for(student=None):
    """The 4 requirements, with this student's status on each."""
    rows = []
    weeks = weeks_of(student) if student else {'soFar': 0, 'total': 0, 'current': 0}
    for r in Requirement.objects.all():
        subs = list(Submission.objects.filter(student=student, requirement=r)) if student else []
        if r.slug == 'weekly':
            status, note = weekly_status(subs, weeks)
        else:
            # a requirement can be several files: anything still waiting means "with your coordinator"
            states = {s.status for s in subs}
            files = f" ({len(subs)} files)" if len(subs) > 1 else ''
            if Submission.Status.REVIEW in states:
                status, note = 'review', 'With your coordinator' + files
            elif Submission.Status.APPROVED in states:
                status, note = 'approved', 'Approved by your coordinator'
            elif subs:
                status, note = 'returned', 'Your coordinator asked for a new copy'
            else:
                status, note = 'missing', EMPTY_NOTE.get(r.slug, 'Not uploaded yet')
        row = {'id': r.slug, 'name': r.name, 'checks': r.checks, 'status': status, 'ai': None, 'note': note}
        if r.slug == 'weekly':
            row['files'] = WEEKLY_FILES
            row['weeks'] = weeks
        rows.append(row)
    return rows


def student_row(s):
    """One student, as the coordinator's folders and the supervisor's lists show them."""
    last = last_time_in(s)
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
        'weeksSoFar': weeks_of(s)['soFar'],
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
        # the student's own uploads, and the dates of each week they can upload for
        oj['uploads'] = [upload_row(x) for x in u.submissions.select_related('student', 'ai_validation')]
        oj['weeks'] = [{'n': n, 'from': nice_date(week_dates(u.program, n)[0]), 'to': nice_date(week_dates(u.program, n)[1])}
                       for n in range(1, weeks_of(u)['current'] + 1)]

    elif u.role == User.Role.SUPERVISOR:
        # a supervisor's trainees = the students assigned to them
        oj['trainees'] = [student_row(s) for s in u.trainees.filter(role=User.Role.STUDENT, is_active=True)]

    elif u.role == User.Role.COORDINATOR:
        # a coordinator's students = the students in the programs they handle
        handled = u.programs_handled.all()
        oj['program'] = program_info(handled.first())
        students = User.objects.filter(role=User.Role.STUDENT, is_active=True, program__in=handled)
        oj['students'] = [student_row(s) for s in students.select_related('program', 'supervisor')]
        oj['uploads'] = [upload_row(x) for x in Submission.objects.filter(student__in=students)
                         .select_related('student', 'ai_validation')]

    elif u.role == User.Role.ADMIN:
        oj['accountList'] = [account_row(a) for a in User.objects.exclude(role=User.Role.ADMIN)
                             .select_related('program', 'supervisor').order_by('-date_joined')]
        oj['programs'] = [program_row(p) for p in Program.objects.select_related('coordinator')]

    return oj
