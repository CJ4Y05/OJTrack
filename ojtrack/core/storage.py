"""Static files with a version stamp, so the browser never runs an old copy.

{% static 'js/login.js' %} becomes /static/js/login.js?v=1765725000, where the
number is the time the file was last changed. Edit the file and the number
changes, so Brave fetches the new version instead of reusing its cached one.
"""
import os

from django.contrib.staticfiles import finders
from django.contrib.staticfiles.storage import StaticFilesStorage


class VersionedStaticStorage(StaticFilesStorage):
    def url(self, name):
        url = super().url(name)
        path = finders.find(name)
        if path:
            url += '?v=%d' % os.path.getmtime(path)
        return url
