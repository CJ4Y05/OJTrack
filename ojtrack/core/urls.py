"""URLs for every OJTrack screen.

Each path has a name (e.g. 'student_hours'). Templates link to a page with
{% url 'student_hours' %}, so if a URL changes here, every link follows.

If you change a URL here, also update the matching links in
static/js/app.js (NAV) and static/js/data.js (ROLE_HOME).
"""
from django.urls import path

from .views import page

urlpatterns = [
    # public landing page with the sign-in panel
    path('', page('landing.html'), name='landing'),

    # Student
    path('student/', page('student/dashboard.html'), name='student_dashboard'),
    path('student/hours/', page('student/hours.html'), name='student_hours'),
    path('student/requirements/', page('student/requirements.html'), name='student_requirements'),

    # Host Supervisor
    path('supervisor/', page('supervisor/dashboard.html'), name='supervisor_dashboard'),
    path('supervisor/confirm/', page('supervisor/confirm.html'), name='supervisor_confirm'),

    # OJT Coordinator
    path('coordinator/', page('coordinator/dashboard.html'), name='coordinator_dashboard'),
    path('coordinator/review/', page('coordinator/review.html'), name='coordinator_review'),
    path('coordinator/review/detail/', page('coordinator/review-detail.html'), name='coordinator_review_detail'),

    # Admin (our own admin role pages; Django's built-in admin stays at /admin/)
    path('admin-panel/', page('panel/dashboard.html'), name='admin_dashboard'),
    path('admin-panel/accounts/', page('panel/accounts.html'), name='admin_accounts'),
    path('admin-panel/program/', page('panel/program.html'), name='admin_program'),
]
