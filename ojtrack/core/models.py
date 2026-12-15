"""The 7 tables of OJTrack (the Crow's Foot ERD):

    User, Program, Requirement, Hours_Log, Submission, AI_Validation, Coord_Review

Each class below is one table. Each attribute is one column. Django adds an
`id` column (the primary key, PK) to every table by itself. A ForeignKey (FK)
is a column that points at a row in another table.
"""
import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models


class Program(models.Model):
    """A degree program, e.g. BSIT. Each has its own hours and dates and one coordinator.

    One coordinator can handle several programs (IT/CS: BSIT and BSCS).
    A coordinator's students = the students whose program points at them.
    """
    code = models.CharField(max_length=10, unique=True)          # BSIT
    name = models.CharField(max_length=120)                      # BS Information Technology
    coordinator = models.ForeignKey(                             # FK -> User (an OJT Coordinator)
        'User', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='programs_handled', limit_choices_to={'role': 'coordinator'})
    required_hours = models.PositiveIntegerField(default=486)
    lunch_minutes = models.PositiveIntegerField(default=60)      # deducted from each day
    start_date = models.DateField()
    end_date = models.DateField()

    class Meta:
        ordering = ['code']

    def __str__(self):
        return self.code


class User(AbstractUser):
    """Every account. Django's AbstractUser already gives username, password (stored
    hashed, never as plain text), first_name, last_name, is_active and last_login."""

    class Role(models.TextChoices):
        STUDENT = 'student', 'Student'
        SUPERVISOR = 'supervisor', 'Host Supervisor'
        COORDINATOR = 'coordinator', 'OJT Coordinator'
        ADMIN = 'admin', 'Admin'

    role = models.CharField(max_length=12, choices=Role.choices, default=Role.STUDENT)
    full_name = models.CharField(max_length=150, blank=True)
    # students only: their program (which decides their coordinator) and their host supervisor
    program = models.ForeignKey(Program, on_delete=models.PROTECT, null=True, blank=True, related_name='students')
    supervisor = models.ForeignKey(
        'self', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='trainees', limit_choices_to={'role': 'supervisor'})
    # host supervisors only
    company = models.CharField(max_length=150, blank=True)
    position = models.CharField(max_length=120, blank=True)
    # the admin gives a temporary password; the person must change it on first sign-in
    must_change_password = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        # the account made with `createsuperuser` is the admin
        if self.is_superuser:
            self.role = self.Role.ADMIN
        super().save(*args, **kwargs)

    @property
    def display_name(self):
        return self.full_name or self.get_full_name() or self.username

    def __str__(self):
        return self.display_name


class Requirement(models.Model):
    """The 4 student requirements, shared by every program. No deadlines."""
    slug = models.SlugField(max_length=20, unique=True)   # cv, weekly, final, coc (the pages use it)
    name = models.CharField(max_length=80, unique=True)
    checks = models.CharField(max_length=255)     # what the AI rule checks look for
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.name


class HoursLog(models.Model):
    """One day of OJT. Time in and time out come from live photos, never typed."""

    class Status(models.TextChoices):
        PENDING = 'pending', 'Waiting for supervisor'
        CONFIRMED = 'confirmed', 'Confirmed'
        RETURNED = 'returned', 'Returned'

    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='hours_logs')
    date = models.DateField()
    time_in = models.DateTimeField()
    time_out = models.DateTimeField(null=True, blank=True)
    photo_in = models.FileField(upload_to='timephotos/')     # shown to the host supervisor only
    photo_out = models.FileField(upload_to='timephotos/', blank=True)
    hours = models.DecimalField(max_digits=4, decimal_places=2, default=0)
    task = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    confirmed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='confirmed_logs')
    note = models.TextField(blank=True)                        # why it was returned

    class Meta:
        db_table = 'core_hours_log'
        ordering = ['-date']
        constraints = [models.UniqueConstraint(fields=['student', 'date'], name='one_log_per_day')]


def submission_path(submission, filename):
    """Where an upload is saved: submissions/<username>/<random>.pdf.

    A random name, never the one the student chose, so nobody can guess a file's
    address and two files never overwrite each other."""
    ext = filename.rsplit('.', 1)[-1].lower()
    return f'submissions/{submission.student.username}/{uuid.uuid4().hex}.{ext}'


class Submission(models.Model):
    """One uploaded file. The weekly requirement is two of these a week (report + DTR)."""

    class Kind(models.TextChoices):
        CV = 'cv', 'CV'
        WEEKLY_REPORT = 'weekly_report', 'Weekly Report'
        DTR = 'dtr', 'DTR'
        FINAL_REPORT = 'final_report', 'Final Report'
        COC = 'coc', 'Certificate of Completion'

    class Status(models.TextChoices):
        REVIEW = 'review', 'With coordinator'
        APPROVED = 'approved', 'Approved'
        RETURNED = 'returned', 'Returned'

    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='submissions')
    requirement = models.ForeignKey(Requirement, on_delete=models.PROTECT, related_name='submissions')
    kind = models.CharField(max_length=15, choices=Kind.choices)
    # weekly report and DTR only: Week 1 is the week of the first Friday of the program (see weekly.py)
    week = models.PositiveSmallIntegerField(null=True, blank=True)
    # saved under a random name (see submission_path); original_name keeps the name the student chose
    file = models.FileField(upload_to=submission_path)
    original_name = models.CharField(max_length=150, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.REVIEW)

    class Meta:
        ordering = ['-uploaded_at']


class AIValidation(models.Model):
    """The AI pre-check of one Submission. It only flags; it NEVER approves or rejects."""

    class Flag(models.TextChoices):
        PASSED = 'passed', 'Passed checks'
        FLAGGED = 'flagged', 'Needs review'
        UNREADABLE = 'unreadable', 'Unreadable'
        OTHER = 'other', 'Other'

    submission = models.OneToOneField(Submission, on_delete=models.CASCADE, related_name='ai_validation')
    detected_type = models.CharField(max_length=40, blank=True)    # CV, Weekly Report, DTR, ..., Other
    confidence = models.DecimalField(max_digits=4, decimal_places=3, default=0)
    flag = models.CharField(max_length=10, choices=Flag.choices)
    reason = models.CharField(max_length=255, blank=True)
    ocr_text = models.TextField(blank=True)
    checked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'core_ai_validation'


class CoordReview(models.Model):
    """The coordinator's final decision on one Submission."""

    class Decision(models.TextChoices):
        APPROVED = 'approved', 'Approved'
        RETURNED = 'returned', 'Returned'

    submission = models.OneToOneField(Submission, on_delete=models.CASCADE, related_name='coord_review')
    coordinator = models.ForeignKey(User, on_delete=models.PROTECT, related_name='reviews')
    decision = models.CharField(max_length=10, choices=Decision.choices)
    note = models.TextField(blank=True)
    reviewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'core_coord_review'
