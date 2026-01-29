from django.urls import path
from django.views.decorators.csrf import csrf_exempt
from . import views

urlpatterns = [
    path("", views.home_api, name="api-home"),
    path("categories/types/", views.category_types_api, name="api-categories-types"),
    path("categories/grouped/", views.categories_grouped_api, name="api-categories-grouped"),
    path("categories/", views.category_list_api, name="api-categories"),
    path("categories/<slug:slug>/", views.category_posts_api, name="api-category-posts"),  # Bu satır önemli
    path("posts/recent/", views.posts_recent_api, name="api-posts-recent"),


]