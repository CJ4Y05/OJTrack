"""Tests for OJTrack. Run in ojtrack/:  ..\\venv\\Scripts\\python manage.py test

Django makes a separate, empty test database (test_ojtrack) for these and deletes
it afterwards, so your real data is never touched.
"""
import json
import shutil
import tempfile
from datetime import date
from types import SimpleNamespace

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Program, Requirement, Submission, User
from .pagedata import build_oj
from .weekly import finish_date, weekly_count

# every role page: (url name, template file, role that may open it)
PAGES = [
    ('student_dashboard', 'student/dashboard.html', 'student'),
    ('student_hours', 'student/hours.html', 'student'),
    ('student_requirements', 'student/requirements.html', 'student'),
    ('supervisor_dashboard', 'supervisor/dashboard.html', 'supervisor'),
    ('supervisor_confirm', 'supervisor/confirm.html', 'supervisor'),
    ('supervisor_evaluation', 'supervisor/evaluation.html', 'supervisor'),
    ('coordinator_dashboard', 'coordinator/dashboard.html', 'coordinator'),
    ('coordinator_students', 'coordinator/students.html', 'coordinator'),
    ('coordinator_review_detail', 'coordinator/review-detail.html', 'coordinator'),
    ('coordinator_evaluations', 'coordinator/evaluations.html', 'coordinator'),
    ('admin_dashboard', 'panel/dashboard.html', 'admin'),
    ('admin_accounts', 'panel/accounts.html', 'admin'),
    ('admin_program', 'panel/program.html', 'admin'),
]
PASSWORD = 'Test-pass-2026'


class OJTestCase(TestCase):
    """One account per role, two programs with different coordinators."""

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser('admin1', password=PASSWORD)
        cls.coord_it = User.objects.create_user('coordit', password=PASSWORD, role='coordinator', full_name='Prof. Ana Reyes')
        cls.coord_ba = User.objects.create_user('coordba', password=PASSWORD, role='coordinator', full_name='Prof. Ben Cruz')
        dates = {'start_date': date(2026, 11, 3), 'end_date': date(2027, 4, 30)}
        cls.bsit = Program.objects.create(code='BSIT', name='BS Information Technology', coordinator=cls.coord_it, **dates)
        cls.bsba = Program.objects.create(code='BSBA', name='BS Business Administration', coordinator=cls.coord_ba,
                                          required_hours=600, **dates)
        cls.sup = User.objects.create_user('sup1', password=PASSWORD, role='supervisor', full_name='Engr. Carlo Lim', company='Office A')
        cls.student = User.objects.create_user('stud1', password=PASSWORD, role='student', full_name='Dina Santos',
                                               program=cls.bsit, supervisor=cls.sup)
        cls.student_ba = User.objects.create_user('stud2', password=PASSWORD, role='student', full_name='Eli Tan',
                                                  program=cls.bsba, supervisor=cls.sup)
        cls.by_role = {'admin': cls.admin, 'coordinator': cls.coord_it, 'supervisor': cls.sup, 'student': cls.student}

    def post_json(self, url, body):
        return self.client.post(url, json.dumps(body), content_type='application/json')


class AccessTests(OJTestCase):
    def test_landing_opens(self):
        response = self.client.get(reverse('landing'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'landing.html')

    def test_pages_need_sign_in(self):
        for name, _, _ in PAGES:
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertRedirects(response, reverse('landing') + '?next=' + reverse(name), fetch_redirect_response=False)

    def test_each_role_opens_only_its_own_pages(self):
        for role, user in self.by_role.items():
            self.client.force_login(user)
            for name, template, page_role in PAGES:
                with self.subTest(role=role, page=name):
                    response = self.client.get(reverse(name))
                    if page_role == role:
                        self.assertEqual(response.status_code, 200)
                        self.assertTemplateUsed(response, template)
                        self.assertContains(response, 'id="oj-data"')
                    else:
                        self.assertEqual(response.status_code, 302)   # sent to their own dashboard

    def test_django_admin_still_works(self):
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, 302)   # sends you to the admin login


class SignInTests(OJTestCase):
    def test_wrong_password(self):
        response = self.post_json(reverse('login'), {'username': 'stud1', 'password': 'nope'})
        self.assertEqual(response.status_code, 400)

    def test_right_password_goes_home(self):
        response = self.post_json(reverse('login'), {'username': 'stud1', 'password': PASSWORD})
        self.assertEqual(response.json()['home'], reverse('student_dashboard'))

    def test_inactive_account_cannot_sign_in(self):
        self.student.is_active = False
        self.student.save()
        response = self.post_json(reverse('login'), {'username': 'stud1', 'password': PASSWORD})
        self.assertEqual(response.status_code, 400)

    def test_temporary_password_must_be_changed(self):
        self.student.must_change_password = True
        self.student.save()
        self.client.force_login(self.student)
        self.assertRedirects(self.client.get(reverse('student_dashboard')), reverse('password_change'))
        response = self.client.post(reverse('password_change'), {
            'old_password': PASSWORD, 'new_password1': 'My-own-pass-77', 'new_password2': 'My-own-pass-77'})
        self.assertRedirects(response, reverse('student_dashboard'), fetch_redirect_response=False)
        self.student.refresh_from_db()
        self.assertFalse(self.student.must_change_password)

    def test_superuser_is_admin(self):
        self.assertEqual(self.admin.role, 'admin')


class DataTests(OJTestCase):
    def test_four_requirements_are_there(self):
        self.assertEqual(list(Requirement.objects.values_list('slug', flat=True)), ['cv', 'weekly', 'final', 'coc'])

    def test_coordinator_sees_only_students_in_their_programs(self):
        names = [s['name'] for s in build_oj(self.coord_it)['students']]
        self.assertEqual(names, ['Dina Santos'])
        names = [s['name'] for s in build_oj(self.coord_ba)['students']]
        self.assertEqual(names, ['Eli Tan'])

    def test_supervisor_sees_their_trainees(self):
        names = sorted(t['name'] for t in build_oj(self.sup)['trainees'])
        self.assertEqual(names, ['Dina Santos', 'Eli Tan'])

    def test_student_gets_their_programs_hours(self):
        self.assertEqual(build_oj(self.student_ba)['program']['requiredHours'], 600)

    def test_only_admin_sees_accounts(self):
        self.assertEqual(build_oj(self.coord_it)['accountList'], [])
        self.assertEqual(len(build_oj(self.admin)['accountList']), 5)


class AdminApiTests(OJTestCase):
    def setUp(self):
        self.client.force_login(self.admin)

    def test_create_student(self):
        response = self.post_json(reverse('api_account_create'), {
            'name': 'Fe Gomez', 'user': 'fgomez', 'role': 'Student', 'password': 'Abcd-Efgh-2345',
            'program': 'BSIT', 'supervisor': 'sup1'})
        self.assertEqual(response.status_code, 200, response.content)
        user = User.objects.get(username='fgomez')
        self.assertEqual((user.role, user.program, user.supervisor), ('student', self.bsit, self.sup))
        self.assertTrue(user.check_password('Abcd-Efgh-2345'))   # saved hashed, still checks
        self.assertNotEqual(user.password, 'Abcd-Efgh-2345')
        self.assertTrue(user.must_change_password)

    def test_username_taken(self):
        response = self.post_json(reverse('api_account_create'), {
            'name': 'X', 'user': 'stud1', 'role': 'Host Supervisor', 'password': 'Abcd-Efgh-2345', 'company': 'B'})
        self.assertEqual(response.status_code, 400)
        self.assertIn('n-user', response.json()['errors'])

    def test_reset_password(self):
        response = self.client.post(reverse('api_account_reset', args=['stud1']))
        new = response.json()['password']
        self.student.refresh_from_db()
        self.assertTrue(self.student.check_password(new))
        self.assertTrue(self.student.must_change_password)

    def test_add_and_update_program(self):
        response = self.post_json(reverse('api_program_create'), {
            'name': 'BS Computer Science', 'code': 'bscs', 'coordinator': 'coordit',
            'hours': 486, 'lunch': 60, 'start': '2026-11-03', 'end': '2027-04-30'})
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(Program.objects.get(code='BSCS').coordinator, self.coord_it)
        response = self.post_json(reverse('api_program_update', args=['BSCS']), {
            'coordinator': 'coordba', 'hours': 500, 'lunch': 30, 'start': '2026-11-03', 'end': '2027-04-30'})
        self.assertEqual(response.status_code, 200, response.content)
        p = Program.objects.get(code='BSCS')
        self.assertEqual((p.coordinator, p.required_hours, p.lunch_minutes), (self.coord_ba, 500, 30))

    def test_end_date_before_start(self):
        response = self.post_json(reverse('api_program_update', args=['BSIT']), {
            'coordinator': 'coordit', 'hours': 486, 'start': '2027-04-30', 'end': '2026-11-03'})
        self.assertEqual(response.status_code, 400)

    def test_only_admin_may_call(self):
        self.client.force_login(self.coord_it)
        response = self.client.post(reverse('api_account_reset', args=['stud1']))
        self.assertEqual(response.status_code, 403)


class DeleteAccountTests(OJTestCase):
    def setUp(self):
        self.client.force_login(self.admin)

    def delete(self, username):
        return self.client.post(reverse('api_account_delete', args=[username]))

    def test_delete_student(self):
        self.assertEqual(self.delete('stud1').status_code, 200)
        self.assertFalse(User.objects.filter(username='stud1').exists())

    def test_delete_supervisor_keeps_trainees(self):
        self.assertEqual(self.delete('sup1').status_code, 200)
        self.student.refresh_from_db()
        self.assertIsNone(self.student.supervisor)

    def test_delete_coordinator_keeps_program(self):
        self.assertEqual(self.delete('coordit').status_code, 200)
        self.bsit.refresh_from_db()
        self.assertIsNone(self.bsit.coordinator)

    def test_admin_cannot_be_deleted(self):
        self.assertEqual(self.delete('admin1').status_code, 404)

    def test_only_admin_may_delete(self):
        self.client.force_login(self.coord_it)
        self.assertEqual(self.delete('stud1').status_code, 403)
        self.assertTrue(User.objects.filter(username='stud1').exists())


class DeleteProgramTests(OJTestCase):
    def setUp(self):
        self.client.force_login(self.admin)

    def test_program_with_students_stays(self):
        response = self.client.post(reverse('api_program_delete', args=['BSIT']))
        self.assertEqual(response.status_code, 400)
        self.assertTrue(Program.objects.filter(code='BSIT').exists())

    def test_empty_program_is_deleted(self):
        self.student.delete()
        response = self.client.post(reverse('api_program_delete', args=['BSIT']))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Program.objects.filter(code='BSIT').exists())
        self.assertTrue(User.objects.filter(username='coordit').exists())   # the coordinator stays

    def test_only_admin_may_delete_programs(self):
        self.client.force_login(self.coord_it)
        self.assertEqual(self.client.post(reverse('api_program_delete', args=['BSBA'])).status_code, 403)


class WeeklyCountTests(TestCase):
    """One Weekly Report + DTR for every Friday of the OJT (core/weekly.py)."""
    program = SimpleNamespace(start_date=date(2026, 11, 2), required_hours=486)   # a Monday

    def test_finish_date_skips_weekends(self):
        # 486 hours = 61 eight-hour days: 12 full weeks, then Monday
        self.assertEqual(finish_date(self.program.start_date, 486), date(2027, 1, 25))

    def test_total_is_the_fridays_until_the_hours_are_done(self):
        self.assertEqual(weekly_count(self.program, date(2026, 11, 2))['total'], 13)

    def test_weeks_so_far_count_fridays_up_to_today(self):
        w = weekly_count(self.program, date(2026, 11, 12))     # a Thursday in week 2
        self.assertEqual((w['soFar'], w['current']), (1, 2))   # week 2 can be uploaded already
        w = weekly_count(self.program, date(2026, 11, 14))     # that Saturday
        self.assertEqual((w['soFar'], w['current']), (2, 2))

    def test_slower_student_needs_more_weeks(self):
        self.assertEqual(weekly_count(self.program, date(2027, 2, 10))['total'], 15)

    def test_finished_student_stops_at_last_time_in(self):
        w = weekly_count(self.program, date(2027, 3, 1), hours_done=486, last_time_in=date(2027, 1, 13))
        self.assertEqual((w['soFar'], w['total'], w['current']), (11, 11, 11))


PDF = b'%PDF-1.4 test file'


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class UploadTests(OJTestCase):
    @classmethod
    def tearDownClass(cls):
        from django.conf import settings
        shutil.rmtree(settings.MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    def upload(self, kind, name='file.pdf', content=PDF, week=None, names=None):
        """Send one file (name) or several (names) for one requirement."""
        data = {'kind': kind, 'files': [SimpleUploadedFile(n, content) for n in (names or [name])]}
        if week:
            data['week'] = week
        return self.client.post(reverse('upload_requirement'), data)

    def setUp(self):
        self.client.force_login(self.student)

    def test_upload_cv(self):
        response = self.upload('cv', 'My CV.pdf')
        self.assertEqual(response.status_code, 200, response.content)
        sub = Submission.objects.get(student=self.student)
        self.assertEqual((sub.kind, sub.status, sub.original_name), ('cv', 'review', 'My CV.pdf'))
        self.assertTrue(sub.file.name.startswith('submissions/stud1/'))   # random name, own folder
        cv = next(r for r in response.json()['requirements'] if r['id'] == 'cv')
        self.assertEqual(cv['status'], 'review')

    def test_weekly_needs_a_week(self):
        self.assertIn('week', self.upload('dtr').json()['errors'])
        self.assertIn('week', self.upload('dtr', week=99).json()['errors'])
        self.assertEqual(self.upload('dtr', week=1).status_code, 200)

    def test_both_files_make_a_week(self):
        self.upload('weekly_report', week=1)
        self.upload('dtr', week=1)
        weekly = next(r for r in build_oj(self.student)['requirements'] if r['id'] == 'weekly')
        self.assertTrue(weekly['note'].startswith('1 of '))
        self.assertNotIn('Friday', weekly['note'])   # no deadlines: never named

    def test_several_files_at_once(self):
        # e.g. a week's daily pages and photos: each file is its own Submission
        response = self.upload('weekly_report', week=1, names=['mon.pdf', 'tue.pdf', 'wed.pdf'])
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(len(response.json()['added']), 3)
        self.assertEqual(Submission.objects.filter(kind='weekly_report', week=1).count(), 3)

    def test_more_files_add_to_the_ones_already_sent(self):
        self.upload('final_report', 'part1.pdf')
        self.upload('final_report', 'part2.pdf')
        self.assertEqual(sorted(Submission.objects.values_list('original_name', flat=True)), ['part1.pdf', 'part2.pdf'])
        final = next(r for r in build_oj(self.student)['requirements'] if r['id'] == 'final')
        self.assertEqual(final['status'], 'review')

    def test_one_bad_file_saves_none(self):
        data = {'kind': 'cv', 'files': [SimpleUploadedFile('good.pdf', PDF), SimpleUploadedFile('bad.pdf', b'MZ')]}
        response = self.client.post(reverse('upload_requirement'), data)
        self.assertEqual(response.status_code, 400)
        self.assertIn('bad.pdf', response.json()['errors']['file'])
        self.assertFalse(Submission.objects.exists())

    def test_too_many_files(self):
        response = self.upload('cv', names=[f'p{i}.pdf' for i in range(21)])
        self.assertEqual(response.status_code, 400)

    def test_remove_a_waiting_file(self):
        self.upload('cv', names=['a.pdf', 'b.pdf'])
        a = Submission.objects.get(original_name='a.pdf')
        response = self.client.post(reverse('remove_submission', args=[a.id]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(Submission.objects.values_list('original_name', flat=True)), ['b.pdf'])

    def test_cannot_remove_approved_or_someone_elses_file(self):
        self.upload('cv', names=['a.pdf', 'b.pdf'])
        a, b = Submission.objects.order_by('original_name')
        a.status = Submission.Status.APPROVED
        a.save()
        self.assertEqual(self.client.post(reverse('remove_submission', args=[a.id])).status_code, 400)
        self.client.force_login(self.student_ba)
        self.assertEqual(self.client.post(reverse('remove_submission', args=[b.id])).status_code, 404)
        self.assertEqual(Submission.objects.count(), 2)

    def test_fake_pdf_is_refused(self):
        response = self.upload('cv', 'virus.pdf', b'MZ not a pdf')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.upload('cv', 'notes.txt', b'hello').status_code, 400)

    def test_only_students_upload(self):
        self.client.force_login(self.coord_it)
        self.assertEqual(self.upload('cv').status_code, 403)

    def test_who_can_open_the_file(self):
        self.upload('cv')
        url = reverse('submission_file', args=[Submission.objects.get().id])
        for user, code in [(self.student, 200), (self.coord_it, 200), (self.coord_ba, 404),
                           (self.sup, 404), (self.student_ba, 404)]:
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(self.client.get(url).status_code, code)

    def test_coordinator_sees_their_students_uploads_only(self):
        self.upload('cv')
        self.assertEqual(len(build_oj(self.coord_it)['uploads']), 1)
        self.assertEqual(build_oj(self.coord_ba)['uploads'], [])


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class SearchTests(OJTestCase):
    """Each role searches only what it may already see (RA 10173)."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cv = Requirement.objects.get(slug='cv')
        for student, name in [(cls.student, 'dina-cv.pdf'), (cls.student_ba, 'eli-cv.pdf')]:
            Submission.objects.create(student=student, requirement=cv, kind='cv',
                                      file=SimpleUploadedFile(name, PDF), original_name=name)

    @classmethod
    def tearDownClass(cls):
        from django.conf import settings
        shutil.rmtree(settings.MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    def find(self, user, q, group='all'):
        self.client.force_login(user)
        response = self.client.get(reverse('search_results'), {'q': q, 'type': group})
        self.assertEqual(response.status_code, 200)
        return response.json()

    def titles(self, result):
        return [r['title'] for r in result['rows']]

    def test_page_opens_for_every_role(self):
        for role, user in self.by_role.items():
            with self.subTest(role=role):
                self.client.force_login(user)
                response = self.client.get(reverse('search'), {'q': 'cv'})
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, 'search.html')

    def test_needs_sign_in(self):
        self.assertEqual(self.client.get(reverse('search_results'), {'q': 'cv'}).status_code, 302)

    def test_each_role_has_its_own_filters(self):
        expected = {'student': ['documents', 'requirements', 'hours'], 'supervisor': ['students', 'hours'],
                    'coordinator': ['students', 'documents'], 'admin': ['accounts', 'programs']}
        for role, user in self.by_role.items():
            with self.subTest(role=role):
                self.assertEqual([g['id'] for g in self.find(user, 'x')['groups']], expected[role])

    def test_student_finds_only_their_own_documents(self):
        result = self.find(self.student, 'cv', 'documents')
        self.assertEqual(self.titles(result), ['dina-cv.pdf'])
        self.assertTrue(result['rows'][0]['newTab'])      # opens the file itself

    def test_coordinator_finds_only_their_programs(self):
        # her name finds her and her files
        self.assertEqual(self.titles(self.find(self.coord_it, 'santos')), ['Dina Santos', 'dina-cv.pdf'])
        self.assertEqual(self.find(self.coord_it, 'eli')['rows'], [])           # BSBA student
        docs = self.find(self.coord_it, 'cv', 'documents')
        self.assertEqual(self.titles(docs), ['dina-cv.pdf'])
        self.assertTrue(docs['rows'][0]['url'].endswith('#stud1/cv'))           # opens the student's folder

    def test_supervisor_finds_only_trainees(self):
        self.assertEqual(sorted(self.titles(self.find(self.sup, 'office a'))), ['Dina Santos', 'Eli Tan'])
        self.assertEqual(self.find(self.sup, 'reyes')['rows'], [])              # a coordinator, not a trainee

    def test_admin_never_sees_documents(self):
        result = self.find(self.admin, 'cv')
        self.assertNotIn('documents', [g['id'] for g in result['groups']])
        self.assertEqual(result['rows'], [])

    def test_every_word_must_match(self):
        self.assertEqual(self.titles(self.find(self.admin, 'bsit dina', 'accounts')), ['Dina Santos'])
        self.assertEqual(self.find(self.admin, 'bsit eli', 'accounts')['rows'], [])

    def test_counts_cover_every_filter(self):
        result = self.find(self.coord_it, 'dina', 'students')
        counts = {g['id']: g['count'] for g in result['groups']}
        self.assertEqual(counts, {'students': 1, 'documents': 1})              # the CV has her name too
        self.assertEqual({r['group'] for r in result['rows']}, {'students'})    # only the chosen filter's rows

    def test_empty_box_finds_nothing(self):
        self.assertEqual(self.find(self.admin, '   ')['rows'], [])