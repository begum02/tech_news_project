from django.contrib import admin
from django.urls import path
from blog import views as blog_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", blog_views.home_api, name="api-home"),
    path("api/categories/types/", blog_views.category_types_api, name="api-categories-types"),
    path("api/categories/grouped/", blog_views.categories_grouped_api, name="api-categories-grouped"),
    path("api/categories/", blog_views.category_list_api, name="api-categories"),
    path("api/categories/<slug:slug>/", blog_views.category_posts_api, name="api-category-posts"),
    path("api/posts/recent/", blog_views.posts_recent_api, name="api-posts-recent"),
    path("api/posts/<int:id>/", blog_views.post_detail_api, name="api-post-detail"),
    path("api/posts/create/", blog_views.create_post_api, name="api-post-create"),
]