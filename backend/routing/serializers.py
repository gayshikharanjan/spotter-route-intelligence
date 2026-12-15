"""DRF request validation serializers for Spotter Route Intelligence API."""

from datetime import datetime
from rest_framework import serializers

from .services.sample_scenarios import SCENARIO_DEFINITIONS


class GeocodeRequestSerializer(serializers.Serializer):
    query = serializers.CharField(max_length=255, allow_blank=False, trim_whitespace=True)


class RoutesRequestSerializer(serializers.Serializer):
    origin_lat = serializers.FloatField(min_value=-90.0, max_value=90.0)
    origin_lon = serializers.FloatField(min_value=-180.0, max_value=180.0)
    dest_lat = serializers.FloatField(min_value=-90.0, max_value=90.0)
    dest_lon = serializers.FloatField(min_value=-180.0, max_value=180.0)
    max_alternatives = serializers.IntegerField(min_value=1, max_value=3, default=3)


class WeatherCheckpointInputSerializer(serializers.Serializer):
    lat = serializers.FloatField(min_value=-90.0, max_value=90.0)
    lon = serializers.FloatField(min_value=-180.0, max_value=180.0)
    eta_utc = serializers.DateTimeField()


class WeatherRequestSerializer(serializers.Serializer):
    checkpoints = WeatherCheckpointInputSerializer(many=True, allow_empty=False)
    load_weight_lbs = serializers.FloatField(min_value=1.0, max_value=200000.0)


class AnalyzeRequestSerializer(serializers.Serializer):
    mode = serializers.ChoiceField(choices=["live", "sample"], default="live")
    scenario_id = serializers.CharField(required=False, allow_blank=True, default="")
    origin = serializers.CharField(max_length=255, required=False, allow_blank=True, trim_whitespace=True)
    destination = serializers.CharField(max_length=255, required=False, allow_blank=True, trim_whitespace=True)
    departure_date = serializers.CharField(max_length=20)
    departure_time = serializers.CharField(max_length=10)
    utc_offset_minutes = serializers.IntegerField(min_value=-840, max_value=840, default=0)
    load_weight_lbs = serializers.FloatField(min_value=1.0, max_value=200000.0)
    interval_miles = serializers.ChoiceField(choices=[10, 25, 50])

    def validate(self, attrs):
        try:
            datetime.strptime(f"{attrs['departure_date']} {attrs['departure_time']}", "%Y-%m-%d %H:%M")
        except ValueError as exc:
            raise serializers.ValidationError(
                {"departure_date": "Provide departure_date as YYYY-MM-DD and departure_time as HH:MM."}
            ) from exc

        mode = attrs.get("mode", "live")
        if mode == "sample":
            scenario_id = attrs.get("scenario_id", "").strip()
            if scenario_id not in SCENARIO_DEFINITIONS:
                raise serializers.ValidationError(
                    {"scenario_id": f"Unknown sample scenario '{scenario_id}'."}
                )
        else:
            origin = (attrs.get("origin") or "").strip()
            destination = (attrs.get("destination") or "").strip()
            if not origin:
                raise serializers.ValidationError({"origin": "Origin location is required."})
            if not destination:
                raise serializers.ValidationError({"destination": "Destination location is required."})
            if origin.lower() == destination.lower():
                raise serializers.ValidationError(
                    {"destination": "Origin and destination must be different locations."}
                )
        return attrs


class RecommendRequestSerializer(serializers.Serializer):
    routes = serializers.ListField(child=serializers.DictField(), allow_empty=False)
