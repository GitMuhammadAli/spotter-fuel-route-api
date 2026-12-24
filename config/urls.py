from django.urls import path

from fuel.views import MapView, TripView

urlpatterns = [
    path("api/trip", TripView.as_view(), name="trip"),
    path("map", MapView.as_view(), name="map"),
]
