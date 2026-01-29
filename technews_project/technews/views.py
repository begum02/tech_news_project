from django.shortcuts import render
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from .models import Category, Post
from .serializers import CategorySerializer, PostSerializer
import logging
import requests
from django.conf import settings
from typing import List, Dict, Tuple, Any, Optional

logger = logging.getLogger(__name__)
API_KEY = getattr(settings, "GUARDIAN_API_KEY", "")  # .env'den gelen değer

# helper constants
GUARDIAN_URL = "https://content.guardianapis.com/search"
GUARDIAN_PAGE_SIZE = 6
SECTIONS: List[Tuple[str, str, str]] = [
    ("web-development", "Web Development", "web development"),
    ("ai", "AI", "ai"),
    ("programming", "Programming", "programming"),
]


def _build_image_url(request, image: Optional[str]) -> Optional[str]:
    if not image:
        return None
    s = str(image)
    if s.startswith("http"):
        return s
    return request.build_absolute_uri(s)


def _post_to_dict(request, p: Any) -> Dict[str, Any]:
    """Normalize a Django Post instance or a guardian-like dict into a common dict
    that contains both snake_case and camelCase fields the frontend may expect.
    """
    # Django model instance
    if hasattr(p, "id") and hasattr(p, "title"):
        image_raw = getattr(p, "image", None)
        image = _build_image_url(request, image_raw)
        date_iso = getattr(p, "date_published", None)
        date_str = date_iso.isoformat() if date_iso else None
        link = getattr(p, "link", "") or ""
        href = link or f"/posts/{getattr(p, 'id', '')}/"

        return {
            "id": p.id,
            "title": p.title,
            "description": getattr(p, "description", "") or "",
            "image": image,
            "image_url": image,
            "link": link,
            "href": href,
            "date": date_str,
            "date_published": date_str,
            "readTime": getattr(p, "read_time", "") or "",
            "read_time": getattr(p, "read_time", "") or "",
            "author": getattr(p, "author_id", None),
            "category": getattr(p, "category_id", None),
        }

    # dict-like (guardian)
    if isinstance(p, dict):
        img = p.get("image") or (p.get("fields") or {}).get("thumbnail")
        date_val = p.get("date") or p.get("webPublicationDate") or None
        link = p.get("link") or p.get("webUrl") or ""
        href = p.get("href") or link

        return {
            "id": p.get("id"),
            "title": p.get("title") or p.get("webTitle") or "",
            "description": p.get("description") or (p.get("fields") or {}).get("trailText", "") or "",
            "image": img,
            "image_url": img,
            "link": link,
            "href": href,
            "date": date_val,
            "date_published": date_val,
            "readTime": p.get("readTime", "") or "",
            "read_time": p.get("read_time", "") or "",
            "author": None,
            "category": None,
        }

    # fallback empty
    return {
        "id": None,
        "title": "",
        "description": "",
        "image": None,
        "image_url": None,
        "link": "",
        "href": "",
        "date": None,
        "date_published": None,
        "readTime": "",
        "read_time": "",
        "author": None,
        "category": None,
    }


def _get_local_posts_for_slug(slug: str, limit: int = GUARDIAN_PAGE_SIZE):
    qs = Post.objects.filter(category__slug__iexact=slug).order_by("-date_published")[:limit]
    if not qs.exists():
        # try matching by name fallback
        label = next((label for s, label, q in SECTIONS if s == slug), None)
        if label:
            qs = Post.objects.filter(category__name__iexact=label).order_by("-date_published")[:limit]
    return qs


def _fetch_guardian(query: str, page_size: int = GUARDIAN_PAGE_SIZE) -> List[Dict]:
    if not API_KEY:
        logger.warning("GUARDIAN_API_KEY missing; set settings.GUARDIAN_API_KEY or env var.")
        return []

    params = {
        "section": "technology",
        "q": query,
        "order-by": "newest",
        "show-fields": "trailText,thumbnail",
        "page-size": page_size,
        "api-key": API_KEY,
        "format": "json",
    }

    try:
        r = requests.get(GUARDIAN_URL, params=params, timeout=8)
        logger.info("Guardian request URL: %s", r.url)
        r.raise_for_status()
        data = r.json()
        return data.get("response", {}).get("results", [])[:page_size]
    except requests.RequestException as exc:
        logger.warning("Guardian request failed for q=%s: %s", query, exc)
        return []
    except ValueError:
        logger.warning("Guardian returned non-JSON for q=%s", query)
        return []


# 🏠 ANA SAYFA (Recent + Guardian)  -- keep function name
@api_view(['GET'])
def home_api(request):
    recent_posts = Post.objects.all().order_by('-date_published')[:5]
    recent_data = PostSerializer(recent_posts, many=True, context={"request": request}).data

    guardian_posts = []
    if API_KEY:
        raw = _fetch_guardian(query="", page_size=5)
        for a in raw:
            guardian_posts.append(_post_to_dict(request, {
                "id": None,
                "title": a.get("webTitle"),
                "description": a.get("fields", {}).get("trailText", ""),
                "image": a.get("fields", {}).get("thumbnail"),
                "link": a.get("webUrl"),
                "date": a.get("webPublicationDate", "")[:10],
            }))

    return Response({
        "recent_posts": recent_data,
        "guardian_posts": guardian_posts,
    })


# 📂 TÜM KATEGORİLERİ LİSTELE (sadece okumak için)
@api_view(['GET'])
def category_list_api(request):
    categories = Category.objects.all()
    return Response(CategorySerializer(categories, many=True).data)


# 📂 BELİRLİ KATEGORİYE AİT POSTLAR
@api_view(['GET'])
def category_posts_api(request, slug):
    """Belirli kategoriye ait postları Guardian API'den getir"""
    
    # SECTIONS'dan query'yi bul
    query = None
    for section_slug, label, section_query in SECTIONS:
        if section_slug == slug:
            query = section_query
            break
    
    if not query:
        return Response({"error": f"Category '{slug}' not found"}, status=404)
    
    # Guardian API'den veri çek
    guardian_data = _fetch_guardian(query=query, page_size=10)
    
    if not guardian_data:
        return Response([])
    
    # Guardian verisini normalize et
    posts = []
    for article in guardian_data:
        post_data = {
            "id": article.get("id"),
            "title": article.get("webTitle", ""),
            "description": article.get("fields", {}).get("trailText", ""),
            "content": article.get("fields", {}).get("trailText", ""),
            "author": "Guardian",
            "date_published": article.get("webPublicationDate", ""),
            "image": article.get("fields", {}).get("thumbnail"),
            "slug": article.get("id"),
            "link": article.get("webUrl", "")
        }
        posts.append(post_data)
    
    return Response(posts)





# 📂 SON 3 POST (Recent)  -- keep function name
@api_view(['GET'])
def posts_recent_api(request):
    posts = Post.objects.all().order_by('-date_published')[:3]
    local_data = [ _post_to_dict(request, p) for p in posts ]

    guardian_posts = []
    if API_KEY:
        raw = _fetch_guardian(query="", page_size=3)
        for a in raw:
            guardian_posts.append(_post_to_dict(request, {
                "id": None,
                "title": a.get("webTitle"),
                "description": a.get("fields", {}).get("trailText", ""),
                "image": a.get("fields", {}).get("thumbnail"),
                "link": a.get("webUrl"),
                "date": a.get("webPublicationDate", "")[:10],
            }))

    combined = local_data + guardian_posts
    return Response({"results": combined})


# 📂 KATEGORİ TİPLERİNİ GETİR  -- keep function name
@api_view(['GET'])
def category_types_api(request):
    types_qs = Category.objects.all().order_by('name').values('id', 'name', 'slug')
    return Response({"types": list(types_qs)})


@api_view(['GET'])
def categories_grouped_api(request):
    result: Dict[str, List[Dict]] = {}
    for slug, label, query in SECTIONS:
        qs = _get_local_posts_for_slug(slug)
        items: List[Dict] = []
        if qs.exists():
            items = [ _post_to_dict(request, p) for p in qs ]
        else:
            raw = _fetch_guardian(query=query, page_size=6)
            items = []
            for a in raw:
                items.append(_post_to_dict(request, {
                    "id": None,
                    "title": a.get("webTitle"),
                    "description": a.get("fields", {}).get("trailText", ""),
                    "image": a.get("fields", {}).get("thumbnail"),
                    "link": a.get("webUrl"),
                    "date": a.get("webPublicationDate", "")[:10],
                }))
        result[label] = items
    return Response(result)
