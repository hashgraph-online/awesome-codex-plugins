"""Django's lists are followed by their names to what takes them in. One that nothing was seen to take in, or that is taken in by a way not read, is marked."""

from __future__ import annotations

import pytest

from adopt_support import forge
from test_undo import write

HEAD = "from django.urls import include, path\nfrom shop import views\n"
VIEWS = "from rest_framework.viewsets import ModelViewSet\ndef index(request): ...\ndef detail(request, pk): ...\nclass Orders(ModelViewSet): ...\n"
SHOP, USERS = "shop_patterns = [path('orders/', views.index)]\n", "user_patterns = [path('users/', views.index)]\n"
ROUTER = "from rest_framework.routers import DefaultRouter\nrouter = DefaultRouter()\nrouter.register('orders', views.Orders)\n"
PARTS = {"parts.py": f"{HEAD}{SHOP}{USERS}urlpatterns = []\n"}
BOTH = ["/api/orders/", "/api/users/"]


def django(urls: str, files: dict[str, str]) -> dict[str, str]:
    """A project whose settings name `shop/urls.py`, which begins with the usual imports."""
    return {"requirements.txt": "django==5.2\ndjangorestframework==3.16.0\n",
            **{f"shop/{name}": text for name, text in {"__init__.py": "", "settings.py": "ROOT_URLCONF = 'shop.urls'\n", "views.py": VIEWS, "urls.py": HEAD + urls, **files}.items()}}


@pytest.mark.parametrize("urls,files,certain,marked", [
    pytest.param(urls, files, certain, marked, id=name) for name, urls, files, certain, marked in (
        ("a list and the name of its app", "polls_patterns = ([path('', views.index), path('<int:pk>/', views.detail)], 'polls')\nurlpatterns = [path('polls/', include(polls_patterns))]\n", {}, ["/polls/", "/polls/<int:pk>/"], []),
        ("two lists as one", f"{SHOP}{USERS}urlpatterns = [path('api/', include(shop_patterns + user_patterns))]\n", {}, BOTH, []),
        ("two lists spread out", f"{SHOP}{USERS}urlpatterns = [path('api/', include([*shop_patterns, *user_patterns]))]\n", {}, BOTH, []),
        ("a list that grows", "api = [path('orders/', views.index)]\napi += [path('users/', views.index)]\napi.append(path('me/', views.index))\nurlpatterns = [path('api/', include(api))]\n", {}, [*BOTH, "/api/me/"], []),
        ("a list that grows below the call that takes it in", f"{SHOP}urlpatterns = [path('api/', include(shop_patterns))]\nshop_patterns += [path('users/', views.index)]\n", {}, BOTH, []),
        ("a list that grows after another one took what it held", f"{SHOP}urlpatterns = [*shop_patterns]\nshop_patterns += [path('users/', views.index)]\n", {}, ["/orders/"], ["/users/"]),
        ("a list with the languages in front", f"from django.conf.urls.i18n import i18n_patterns\n{SHOP}urlpatterns = i18n_patterns(*shop_patterns)\n", {}, ["/${language}/orders/"], []),
        ("lists of another file", "from shop.parts import shop_patterns as shop, user_patterns\nurlpatterns = [path('api/', include(shop)), path('api/', include(user_patterns))]\n", PARTS, BOTH, []),
        ("lists that a module holds", "from shop import parts\nurlpatterns = [path('api/', include(parts.shop_patterns + parts.user_patterns))]\n", PARTS, BOTH, []),
        ("a module", "import shop.orders\nurlpatterns = [path('api/', include(shop.orders))]\n", {"orders.py": f"{HEAD}urlpatterns = [path('orders/', views.index)]\n"}, ["/api/orders/"], []),
        ("a table that another file adds to its own", "from shop.orders import urlpatterns as orders\nurlpatterns = [path('users/', views.index)] + orders\n", {"orders.py": f"{HEAD}urlpatterns = [path('orders/', views.index)]\n"}, ["/users/", "/orders/"], []),
        ("a table that a file has from another", "from shop.orders import *\nurlpatterns += [path('users/', views.index)]\n", {"orders.py": f"{HEAD}urlpatterns = [path('orders/', views.index)]\n"}, ["/users/", "/orders/"], []),
        ("a list added together with files", "from django.conf.urls.static import static\nurlpatterns = [path('orders/', views.index)]\nurlpatterns += static('/media/', document_root='media') + [path('users/', views.index)]\n", {}, ["/orders/", "/users/"], []),
        ("a list of one name that others had before", "api = [path('orders/', views.index)]\nurlpatterns = [path('v1/', include(api))]\napi = [path('users/', views.index)]\nurlpatterns += [path('v2/', include(api))]\n", {}, ["/v1/orders/", "/v2/users/"], []),
        ("a router added to the table", f"{ROUTER}urlpatterns = [path('me/', views.index)]\nurlpatterns += router.urls\n", {}, ["/me/", "/orders"], []),
        ("a router and the name of its app", f"{ROUTER}urlpatterns = [path('api/', include((router.urls, 'shop'), namespace='shop'))]\n", {}, ["/api/orders"], []),
        ("the routers of another file's table", "from shop import api\nurlpatterns = [path('api/', include(api))]\n", {"api.py": f"{HEAD}{ROUTER}urlpatterns = router.urls\n"}, ["/api/orders"], []),
        ("no slash in between", "urlpatterns = [\n    path('v2', include([path('users', views.index)])),\n    path('v3', include([path('/users', views.index)])),\n    path('v4', include([path('/users', views.index), more()])),\n]\n", {}, ["/v3/users"], ["/v2/users", "/v4/users"]),
        ("the table inside itself", "from django.conf import settings\nurlpatterns = [path('orders/', views.index)]\nif settings.BASE:\n    urlpatterns = [path('base/', include(urlpatterns))]\n", {}, [], ["/base/orders/"]),
        ("a list out of a dictionary", "PATTERNS = {'shop': [path('orders/', views.index)]}\nurlpatterns = [path('api/', include(PATTERNS['shop']))]\n", {}, [], ["/orders/"]),
        ("a part of a list", "shop = [path('orders/', views.index), path('users/', views.index)]\nurlpatterns = [path('api/', include(shop[1:]))]\n", {}, [], ["/orders/", "/users/"]),
        ("what a function gives that has the name of one here", "import shop.parts\nimport shop.views\ndef given():\n    return [path('users/', views.index)]\nurlpatterns = [path('api/', include(shop.parts.given()))]\n", {
            "parts.py": f"{HEAD}def given():\n    return [path('orders/', views.index)]\nurlpatterns = []\n"}, [], ["/api/users/", "/orders/"]),
        ("one of two lists", f"from django.conf import settings\n{SHOP}{USERS}urlpatterns = [path('api/', include(shop_patterns if settings.SHOP else user_patterns))]\n", {}, BOTH, []),
        ("a list that only a setting changes", f"from django.conf import settings\n{SHOP}if settings.USERS:\n    shop_patterns = [path('users/', views.index)]\nurlpatterns = [path('api/', include(shop_patterns))]\n", {}, [], BOTH),
        ("a list that nothing takes in", f"{SHOP}{USERS}urlpatterns = [path('api/', include(shop_patterns))]\n", {}, ["/api/orders/"], ["/users/"]),
        ("a list that a function of the project is given", f"from shop.wrap import wrap\n{SHOP}urlpatterns = [path('api/', include(wrap(shop_patterns)))]\n", {"wrap.py": "def wrap(patterns):\n    return [path('v1/', include(patterns))]\n"}, [], ["/orders/"]),
        ("the sockets of Channels", "urlpatterns = [path('api/', views.index)]\n", {
            "routing.py": "from django.urls import path\nfrom shop import consumers\nwebsocket_urlpatterns = [path('ws/orders/', consumers.Orders.as_asgi())]\nold_urlpatterns = [path('ws/old/', consumers.Orders.as_asgi())]\nurlpatterns = []\n",
            "asgi.py": "from channels.routing import ProtocolTypeRouter, URLRouter\nfrom shop.routing import websocket_urlpatterns\napplication = ProtocolTypeRouter({'websocket': URLRouter(websocket_urlpatterns)})\n"}, ["/api/", "/ws/orders/"], ["/ws/old/"]),
        # What names a table besides, and takes it in nowhere.
        ("a helper for tests beside the table", f"{SHOP}urlpatterns = [path('api/', include(shop_patterns))]\n", {
            "helpers.py": "from django.test import override_settings\nfrom django.urls import include, path\nfrom shop.urls import urlpatterns as shop\nurlpatterns = [path('tried/', include(shop))]\ntried = override_settings(ROOT_URLCONF=__name__)\n"}, ["/api/orders/"], []),
        ("the addresses of an app within another", "from django.apps import apps\nurlpatterns = [path('', include(apps.get_app_config('shop').urls[0]))]\n", {
            "apps.py": "from django.apps import AppConfig, apps\nfrom django.urls import include, path\nfrom shop import views\nclass ShopConfig(AppConfig):\n    name = 'shop'\n    def ready(self):\n        self.reviews_app = apps.get_app_config('reviews')\n    def get_urls(self):\n        return [path('reviews/', include(self.reviews_app.urls[0]))]\n    @property\n    def urls(self):\n        return self.get_urls(), 'shop', 'shop'\n",
            "reviews/apps.py": "from django.apps import AppConfig\nfrom django.urls import path\nfrom shop import views\nclass ReviewsConfig(AppConfig):\n    name = 'shop.reviews'\n    label = 'reviews'\n    def get_urls(self):\n        return [path('add/', views.index)]\n    @property\n    def urls(self):\n        return self.get_urls(), 'reviews', 'reviews'\n"}, ["/reviews/add/"], []),
        ("addresses that an app says in a method", "from django.apps import apps\nurlpatterns = [path('', include(apps.get_app_config('shop').urls[0]))]\n", {
            "apps.py": "from django.apps import AppConfig\nclass ShopConfig(AppConfig):\n    name = 'shop'\n    def get_urls(self):\n        from django.urls import path\n        from shop import views\n        urlpatterns = [path('orders/', views.index)]\n        return urlpatterns\n    @property\n    def urls(self):\n        return self.get_urls(), 'shop', 'shop'\n"}, ["/orders/"], []))])
def test_a_list_of_django_is_followed_to_where_it_is_taken_in(tmp_path, urls, files, certain, marked):
    write(tmp_path, django(urls, files))
    ways = [way for way in forge.adopt_ways.find(tmp_path)[1] if way.kind == "route"]
    said = [sorted(way.name.partition(" ")[2] for way in ways if way.unsure == unsure) for unsure in (False, True)]
    assert said == [sorted(certain), sorted(marked)]


@pytest.mark.parametrize("urls", [
    "from health_check import patterns\nurlpatterns = [path('api/', include(patterns.all))]\n",
    "from debug_toolbar.toolbar import debug_toolbar_urls\nurlpatterns = [path('api/', views.index)] + debug_toolbar_urls()\n"])
def test_a_list_that_only_a_package_has_is_named(tmp_path, urls):
    write(tmp_path, django(urls, {}))
    assert any("What is hung up at shop/urls.py:4 was not found" in gap for gap in forge.adopt_ways.find(tmp_path)[2])


def test_a_table_whose_brackets_do_not_close_lists_each_address_once(tmp_path):
    """While somebody types, each list in which the address stands goes on to the end of the file: it stands in the innermost one."""
    write(tmp_path, django("urlpatterns = [" + "path('a/', include([" * 40 + "path('list/', views.index)" + "]))" * 30 + "]\n", {}))
    assert [way.name.rpartition("/a/")[2] for way in forge.adopt_ways.find(tmp_path)[1] if way.kind == "route"] == ["list/"]
