"""URL routing for Spotter Route Intelligence API endpoints."""

from django.urls import path

from . import views

urlpatterns = [
    path("health/", views.health_view, name="api-health"),
    path("samples/", views.samples_list_view, name="api-samples"),
    path("geocode/", views.geocode_view, name="api-geocode"),
    path("routes/", views.routes_view, name="api-routes"),
    path("weather/", views.weather_view, name="api-weather"),
    path("analyze/", views.analyze_view, name="api-analyze"),
    path("recommend/", views.recommend_view, name="api-recommend"),
]
