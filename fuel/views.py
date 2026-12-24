from django.views.generic import TemplateView
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from .places import PlaceError
from .planner import plan_trip
from .routing import NoRouteError, RoutingError
from .stops import NoStationInRange

STATUS_BY_ERROR = {PlaceError: 400, NoRouteError: 422, NoStationInRange: 422, RoutingError: 502}


class TripQuery(serializers.Serializer):
    start = serializers.CharField(max_length=120)
    finish = serializers.CharField(max_length=120)


class TripView(APIView):
    """GET /api/trip?start=Chicago, IL&finish=Denver, CO"""

    def get(self, request):
        query = TripQuery(data=request.query_params)
        query.is_valid(raise_exception=True)
        try:
            plan = plan_trip(query.validated_data["start"], query.validated_data["finish"])
        except tuple(STATUS_BY_ERROR) as error:
            return Response({"detail": str(error)}, status=STATUS_BY_ERROR[type(error)])
        return Response(plan)


class MapView(TemplateView):
    """The same trip on a map, for people. It reads the API above."""

    template_name = "map.html"
