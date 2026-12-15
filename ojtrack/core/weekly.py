"""How many Weekly Reports (each with its DTR) a student needs.

The rule: one Weekly Report + one DTR for every Friday in the student's OJT.
There is no deadline, so the pages never say "due Friday". The Fridays are only
used to count the weeks.

- Week 1 is the week of the first Friday on or after the program's start date,
  week 2 the next Friday, and so on.
- Weeks so far = the Fridays from the start date up to today.
- Weeks in total = the Fridays from the start date up to the day the student
  would finish their required hours at 8 hours a day, Monday to Friday. A
  finishing week that ends before Friday still counts as one week.
- When a student is slower than that, the total grows with the weeks so far.
- When a student has finished their hours, the count stops at the week of
  their last time-in.

Example: start Mon Nov 2, 486 hours -> 61 working days -> last day Mon Jan 25,
so the Fridays are Nov 6 ... Jan 29: 13 weeks, 26 files.
"""
from datetime import timedelta
from math import ceil

HOURS_PER_DAY = 8
FRIDAY = 4   # Monday is 0


def friday_on_or_after(d):
    return d + timedelta(days=(FRIDAY - d.weekday()) % 7)


def week_friday(d):
    """The Friday of d's Monday-to-Sunday week (Saturday and Sunday belong to the Friday before)."""
    return d + timedelta(days=FRIDAY - d.weekday())


def fridays_between(start, end):
    """How many Fridays from start to end, both days included."""
    first = friday_on_or_after(start)
    if end < first:
        return 0
    return (end - first).days // 7 + 1


def finish_date(start, required_hours):
    """The last working day if the student does 8 hours every Monday to Friday."""
    days = ceil(required_hours / HOURS_PER_DAY)
    d = start
    while d.weekday() > FRIDAY:          # a Saturday or Sunday start begins on Monday
        d += timedelta(days=1)
    while days > 1:
        d += timedelta(days=1)
        if d.weekday() <= FRIDAY:
            days -= 1
    return d


def week_dates(program, n):
    """Monday and Friday of week n, e.g. (Nov 2, Nov 6) for week 1."""
    friday = friday_on_or_after(program.start_date) + timedelta(weeks=n - 1)
    return friday - timedelta(days=FRIDAY), friday


def weekly_count(program, today, hours_done=0, last_time_in=None):
    """{'soFar': weeks counted up to today, 'total': weeks for the whole OJT,
        'current': the newest week a student may upload for}"""
    if not program:
        return {'soFar': 0, 'total': 0, 'current': 0}
    start = program.start_date
    total = fridays_between(start, week_friday(finish_date(start, program.required_hours)))
    so_far = fridays_between(start, today)
    # this week counts as soon as it starts, so a student can upload before the weekend
    current = fridays_between(start, week_friday(today))

    if hours_done >= program.required_hours and last_time_in:
        # finished: the weeks they actually worked, up to their last time-in
        total = so_far = current = fridays_between(start, week_friday(last_time_in))
    else:
        total = max(total, current)
    return {'soFar': min(so_far, total), 'total': total, 'current': min(current, total)}
