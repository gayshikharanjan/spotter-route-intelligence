"""Domain exceptions and centralized DRF exception handler."""

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler


class ServiceError(Exception):
    """Base domain exception for external or internal service failures."""

    code = "service_error"
    http_status = status.HTTP_502_BAD_GATEWAY

    def __init__(self, message: str, details=None, code: str | None = None, http_status: int | None = None):
        super().__init__(message)
        self.message = message
        self.details = details
        if code:
            self.code = code
        if http_status:
            self.http_status = http_status


class GeocodingError(ServiceError):
    """Raised when geocoding cannot resolve a location or fails upstream."""

    code = "geocoding_error"
    http_status = status.HTTP_400_BAD_REQUEST


class RoutingProviderError(ServiceError):
    """Raised when route generation fails across configured providers."""

    code = "routing_provider_error"
    http_status = status.HTTP_502_BAD_GATEWAY


class WeatherProviderError(ServiceError):
    """Raised when weather data cannot be retrieved from Open-Meteo."""

    code = "weather_provider_error"
    http_status = status.HTTP_502_BAD_GATEWAY


def custom_exception_handler(exc, context):
    """Normalize DRF and domain errors into a predictable JSON structure."""
    if isinstance(exc, ServiceError):
        payload = {
            "error": {
                "code": exc.code,
                "message": exc.message,
            }
        }
        if exc.details is not None:
            payload["error"]["details"] = exc.details
        return Response(payload, status=exc.http_status)

    response = exception_handler(exc, context)
    if response is not None:
        return Response(
            {
                "error": {
                    "code": "validation_error" if response.status_code == 400 else "api_error",
                    "message": "Request validation failed." if response.status_code == 400 else str(exc),
                    "details": response.data,
                }
            },
            status=response.status_code,
        )

    return Response(
        {
            "error": {
                "code": "internal_server_error",
                "message": "An unexpected server error occurred.",
            }
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
