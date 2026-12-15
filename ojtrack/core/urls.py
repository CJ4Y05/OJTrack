"""URLs for every OJTrack screen.

Each path has a name (e.g. 'student_hours'). Templates link to a page with
{% url 'student_hours' %}, so if a URL changes here, every link follows.

If you change a URL here, also update the matching links in
static/js/app.js (NAV) and static/js/data.js (ROLE_HOME).
"""
from django.urls import path

from . import views
from .models import User
from .views import role_page

S, H, C, A = User.Role.STUDENT, User.Role.SUPERVISOR, User.Role.COORDINATOR, User.Role.ADMIN

urlpatterns = [
    # public landing page with the sign-in panel
    path('', views.landing, name='landing'),
    path('login/', views.sign_in, name='login'),
    path('logout/', views.sign_out, name='logout'),
    path('password/', views.password_change, name='password_change'),
    # search, for every role (each role searches only what it may see)
    path('search/', views.search_page, name='search'),
    path('search/results/', views.search_results, name='search_results'),

    # Student
    path('student/', role_page('student/dashboard.html', S), name='student_dashboard'),
    path('student/hours/', role_page('student/hours.html', S), name='student_hours'),
    path('student/requirements/', role_page('student/requirements.html', S), name='student_requirements'),
    path('student/requirements/upload/', views.upload_requirement, name='upload_requirement'),
    path('student/requirements/<int:pk>/remove/', views.remove_submission, name='remove_submission'),
    # one uploaded file, for the student who sent it and their coordinator only
    path('files/<int:pk>/', views.submission_file, name='submission_file'),

    # Host Supervisor
    path('supervisor/', role_page('supervisor/dashboard.html', H), name='supervisor_dashboard'),
    path('supervisor/confirm/', role_page('supervisor/confirm.html', H), name='supervisor_confirm'),
    path('supervisor/evaluation/', role_page('supervisor/evaluation.html', H), name='supervisor_evaluation'),

    # OJT Coordinator
    path('coordinator/', role_page('coordinator/dashboard.html', C), name='coordinator_dashboard'),
    # one folder per student (replaced the flat review queue)
    path('coordinator/students/', role_page('coordinator/students.html', C), name='coordinator_students'),
    path('coordinator/review/detail/', role_page('coordinator/review-detail.html', C), name='coordinator_review_detail'),
    path('coordinator/evaluations/', role_page('coordinator/evaluations.html', C), name='coordinator_evaluations'),

    # Admin (our own admin role pages; Django's built-in admin stays at /admin/)
    path('admin-panel/', role_page('panel/dashboard.html', A), name='admin_dashboard'),
    path('admin-panel/accounts/', role_page('panel/accounts.html', A), name='admin_accounts'),
    path('admin-panel/program/', role_page('panel/program.html', A), name='admin_program'),
    # what the Accounts and Programs pages send (JSON)
    path('admin-panel/api/accounts/', views.api_account_create, name='api_account_create'),
    path('admin-panel/api/accounts/<str:username>/reset/', views.api_account_reset, name='api_account_reset'),
    path('admin-panel/api/accounts/<str:username>/delete/', views.api_account_delete, name='api_account_delete'),
    path('admin-panel/api/programs/', views.api_program_create, name='api_program_create'),
    path('admin-panel/api/programs/<str:code>/', views.api_program_update, name='api_program_update'),
    path('admin-panel/api/programs/<str:code>/delete/', views.api_program_delete, name='api_program_delete'),
]
