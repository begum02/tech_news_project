from django.conf import settings
from django.db import models
from django.utils import timezone

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True)
    icon = models.CharField(max_length=50, blank=True, null=True)

    class Meta:
        verbose_name_plural = "Categories"  # <- düzeltme eklendi

    def __str__(self):
        return self.name


class Post(models.Model):
    # kategori zorunlu (mevcut davranış)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="posts")

    # yeni: yazar alanı (başlangıçta nullable koydum, sonra required yapabilirsiniz)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="posts",
        null=True,
        blank=True,
    )

    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    image = models.URLField(blank=True, null=True)
    link = models.URLField(blank=True, null=True)
    date_published = models.DateTimeField(default=timezone.now)
    read_time = models.CharField(max_length=20, default="5 min read")

    def __str__(self):
        return self.title
