"""Search: one page for every role, with filters (Students, Documents, ...).

How it works, step by step:
1. Each role has its own groups to search (GROUPS). A student never searches
   other students, and nobody but the student and their coordinator searches a
   student's documents (RA 10173: each role sees only what it already sees).
2. For each group we take the rows that role may see (the same rules as the pages)
   and turn each row into a small dict: title, sub line, link, and `text`, the
   words we search in.
3. A row matches when every word typed is somewhere in its text, in any order
   and any case: "andrea dtr" finds Andrea's DTR files.

The lists are small (one class of OJT students), so searching them in Python is
fast enough and much easier to read than a database full-text index.
"""
from django.urls import reverse

from .models import HoursLog, Program, Requirement, Submission, User
from .pagedata import KIND_REQUIREMENT, confirmed_hours, nice_date, num

MAX_WORDS = 8          # words read from the box
MAX_PER_GROUP = 50     # rows shown per group

# what each role can search, in the order the filter chips show them
GROUPS = {
    User.Role.STUDENT: [('documents', 'Documents'), ('requirements', 'Requirements'), ('hours', 'Hours')],
    User.Role.SUPERVISOR: [('students', 'Trainees'), ('hours', 'Hours')],
    User.Role.COORDINATOR: [('students', 'Students'), ('documents', 'Documents')],
    User.Role.ADMIN: [('accounts', 'Accounts'), ('programs', 'Programs')],
}
# what the search box suggests, per role
HINTS = {
    User.Role.STUDENT: 'a file name, a requirement, a week ("week 3") or a date',
    User.Role.SUPERVISOR: "a trainee's name, a task or a date",
    User.Role.COORDINATOR: 'a student, a program, a file name, a week ("week 3") or "dtr"',
    User.Role.ADMIN: 'a name, a username, a company or a program code',
}


def row(text, **fields):
    """One result. `text` is every word it can be found by (kept lower-case)."""
    fields['text'] = ' '.join(str(t) for t in text if t).lower()
    return fields


# ---------- the rows each role may see ----------

def document_rows(subs, for_coordinator):
    rows = []
    for s in subs.select_related('student', 'ai_validation'):
        req = KIND_REQUIREMENT[s.kind]
        week = f'Week {s.week}' if s.week else ''
        flag = s.ai_validation.get_flag_display() if hasattr(s, 'ai_validation') else 'Not checked yet'
        if for_coordinator:
            # open the student's folder at the right place (#username/weekly/3)
            path = '/'.join(str(p) for p in [s.student.username, req, s.week] if p)
            url, new_tab = reverse('coordinator_students') + '#' + path, False
        else:
            url, new_tab = reverse('submission_file', args=[s.id]), True
        name = s.original_name or s.file.name.rsplit('/', 1)[-1]
        sub = ' · '.join(x for x in [s.student.display_name if for_coordinator else '',
                                     s.get_kind_display() + (', ' + week if week else ''),
                                     nice_date(s.uploaded_at.date())] if x)
        rows.append(row([name, s.student.display_name, s.student.username, s.get_kind_display(), week,
                         nice_date(s.uploaded_at.date()), s.get_status_display(), flag],
                        group='documents', icon='file', title=name, sub=sub, url=url, newTab=new_tab,
                        status=s.status, ext=name.rsplit('.', 1)[-1].lower() if '.' in name else ''))
    return rows


def student_rows(students, url):
    rows = []
    for s in students.select_related('program', 'supervisor'):
        program = s.program.code if s.program else ''
        company = s.supervisor.company if s.supervisor else ''
        need = s.program.required_hours if s.program else 0
        rows.append(row([s.display_name, s.username, program, s.program.name if s.program else '', company],
                        group='students', icon='user', title=s.display_name,
                        sub=' · '.join(x for x in [program, company] if x) or 'No program yet',
                        url=url(s), initials=''.join(w[0] for w in s.display_name.split()[:2]).upper(),
                        meta=f'{confirmed_hours(s)} / {need} h' if need else ''))
    return rows


def hours_rows(logs, url, with_name):
    rows = []
    for log in logs.select_related('student'):
        day = nice_date(log.date)
        rows.append(row([day, log.date.strftime('%A'), log.task, log.get_status_display(),
                         log.student.display_name if with_name else ''],
                        group='hours', icon='clock',
                        title=(log.student.display_name + ' · ' + day) if with_name else day,
                        sub=log.task or 'No task written', url=url, status=log.status,
                        meta=f'{num(log.hours)} h'))
    return rows


def rows_for(user, group):
    """Every row of one group that this user may see."""
    role = user.role
    if role == User.Role.STUDENT:
        if group == 'documents':
            return document_rows(user.submissions.all(), for_coordinator=False)
        if group == 'requirements':
            return [row([r.name, r.checks], group='requirements', icon='file', title=r.name,
                        sub='Checks: ' + r.checks, url=reverse('student_requirements') + '#r-' + r.slug)
                    for r in Requirement.objects.all()]
        if group == 'hours':
            return hours_rows(user.hours_logs.all(), reverse('student_hours'), with_name=False)

    if role == User.Role.SUPERVISOR:
        trainees = user.trainees.filter(role=User.Role.STUDENT, is_active=True)
        if group == 'students':
            return student_rows(trainees, lambda s: reverse('supervisor_confirm'))
        if group == 'hours':
            return hours_rows(HoursLog.objects.filter(student__in=trainees), reverse('supervisor_confirm'), with_name=True)

    if role == User.Role.COORDINATOR:
        students = User.objects.filter(role=User.Role.STUDENT, is_active=True, program__in=user.programs_handled.all())
        if group == 'students':
            return student_rows(students, lambda s: reverse('coordinator_students') + '#' + s.username)
        if group == 'documents':
            return document_rows(Submission.objects.filter(student__in=students), for_coordinator=True)

    if role == User.Role.ADMIN:
        if group == 'accounts':
            return [row([a.display_name, a.username, a.get_role_display(), a.company, a.position,
                         a.program.code if a.program else ''],
                        group='accounts', icon='users', title=a.display_name,
                        sub=' · '.join(x for x in [a.get_role_display(), a.username,
                                                   a.program.code if a.program else a.company] if x),
                        url=reverse('admin_accounts') + '#' + a.username,
                        initials=''.join(w[0] for w in a.display_name.split()[:2]).upper())
                    for a in User.objects.exclude(role=User.Role.ADMIN).select_related('program')]
        if group == 'programs':
            return [row([p.code, p.name, p.coordinator.display_name if p.coordinator else ''],
                        group='programs', icon='settings', title=p.code + ' · ' + p.name,
                        sub=(p.coordinator.display_name if p.coordinator else 'No coordinator yet') +
                        f' · {p.required_hours} hours',
                        url=reverse('admin_program') + '#' + p.code)
                    for p in Program.objects.select_related('coordinator')]
    return []


def run_search(user, q, group='all'):
    """What the search page shows: the groups (with counts) and the matching rows."""
    groups = GROUPS.get(user.role, [])
    words = (q or '').lower().split()[:MAX_WORDS]
    result = {'q': ' '.join((q or '').split())[:120], 'group': group if group in dict(groups) else 'all',
              'hint': HINTS.get(user.role, ''), 'groups': [], 'rows': []}
    for gid, label in groups:
        found = [r for r in rows_for(user, gid) if all(w in r['text'] for w in words)] if words else []
        result['groups'].append({'id': gid, 'label': label, 'count': len(found)})
        if result['group'] in ('all', gid):
            for r in found[:MAX_PER_GROUP]:
                r.pop('text')          # the page doesn't need it
                result['rows'].append(r)
    return result
