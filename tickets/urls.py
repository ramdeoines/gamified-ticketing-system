from django.urls import path

from . import views

urlpatterns = [
    path("", views.queue, name="queue"),
    path("create/", views.create, name="create"),
    path("ticket/<int:pk>/", views.ticket_detail, name="detail"),
]