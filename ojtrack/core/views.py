"""Page views for OJTrack.

Step 1 (now): every page is a plain template. Django finds the HTML file in
ojtrack/templates/ and sends it to the browser. The numbers on the pages still
come from the sample data in static/js/data.js.

Later iterations replace these with real views that read the database and
check the user's role before showing a page.
"""
from django.views.generic import TemplateView


def page(template_name):
    """Make a view that only shows one template.

    TemplateView is Django's ready-made "just render this file" view.
    Example: page('student/hours.html') shows templates/student/hours.html.
    """
    return TemplateView.as_view(template_name=template_name)
