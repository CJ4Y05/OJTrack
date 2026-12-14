"""Tests for OJTrack. Run in ojtrack/:  ..\\venv\\Scripts\\python manage.py test

Django makes a separate, empty test database (test_ojtrack) for these and deletes
it afterwards, so your real data is never touched.
"""
import json
from datetime import date

from django.test import TestCase
from django.urls import reverse

from .models import Program, Requirement, User
from .pagedata import build_oj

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
