from django.test import TestCase
from django.urls import reverse

# every page: (url name, template file)
PAGES = [
    ('landing', 'landing.html'),
    ('student_dashboard', 'student/dashboard.html'),
    ('student_hours', 'student/hours.html'),
    ('student_requirements', 'student/requirements.html'),
    ('supervisor_dashboard', 'supervisor/dashboard.html'),
    ('supervisor_confirm', 'supervisor/confirm.html'),
    ('coordinator_dashboard', 'coordinator/dashboard.html'),
    ('coordinator_review', 'coordinator/review.html'),
    ('coordinator_review_detail', 'coordinator/review-detail.html'),
    ('admin_dashboard', 'panel/dashboard.html'),
    ('admin_accounts', 'panel/accounts.html'),
    ('admin_program', 'panel/program.html'),
]


class PageTests(TestCase):
    def test_every_page_opens(self):
        for name, template in PAGES:
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, template)

    def test_role_pages_use_the_shell(self):
        for name, template in PAGES[1:]:
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertTemplateUsed(response, 'app_base.html')
                self.assertContains(response, 'id="sidebar"')

    def test_django_admin_still_works(self):
        # our admin role pages live at /admin-panel/, so /admin/ stays Django's
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, 302)  # sends you to the admin login
