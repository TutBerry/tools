from django.urls import path

from tutberry.api_booking import create_booking
from tutberry.api_my_bookings import cancel_booking, my_bookings
from tutberry.api_search import list_available_listings
from tutberry.metrics import metrics
from tutberry.readiness import ready
from tutberry.token_api import obtain_token, refresh_token
from tutberry.views import health, version

urlpatterns = [path('api/token', obtain_token), path('api/token/refresh', refresh_token), path('ready', ready), path('metrics', metrics), path('health', health), path('version', version), path('api/bookings', create_booking), path('api/my-bookings', my_bookings), path('api/bookings/<uuid:booking_id>/cancellation', cancel_booking), path('api/listings', list_available_listings)]
