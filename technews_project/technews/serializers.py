from rest_framework import serializers
from .models import Category, Post

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug", "icon"]

class PostSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = ["id", "category", "title", "description", "image", "image_url", "link", "date_published", "read_time", "author"]

    def get_image_url(self, obj):
        request = self.context.get("request")
        if obj.image:
            # if image is a relative/media path, build absolute URL; if already full URL, return it
            if request and not obj.image.startswith("http"):
                return request.build_absolute_uri(obj.image)
            return obj.image
        return None
