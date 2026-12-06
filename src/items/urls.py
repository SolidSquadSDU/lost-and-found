from django.urls import path

from . import views

urlpatterns = [
    path("", views.item_list, name="item_list"),
    path("report/", views.report_item_view, name="report_item"),
    path("<int:item_id>/", views.item_detail, name="item_detail"),
    path("<int:item_id>/security/", views.toggle_security_view, name="toggle_security"),
    path("api/", views.item_list_api, name="item_list_api"),
    path("api/<int:item_id>/", views.item_detail_api, name="item_detail_api"),
]
