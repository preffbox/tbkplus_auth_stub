# sitemaps.py
from django.contrib.sitemaps import Sitemap
from django.urls import reverse

class StaticViewSitemap(Sitemap):
    changefreq = "weekly"
    priority = 1.0

    def items(self):
        # Здесь указываем имена url-шаблонов из urlpatterns
        return ['index', 'documents', 'news', 'contacts', 'partnership']

    def location(self, item):
        return reverse(item)
