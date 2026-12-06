from django.urls import path

from . import views

urlpatterns = [
    path("pending/", views.pending_claims_view, name="pending_claims"),
    path("mine/", views.my_claims_view, name="my_claims"),
    path("item/<int:item_id>/create/", views.create_claim_view, name="create_claim"),
    path("<int:claim_id>/", views.claim_detail_view, name="claim_detail"),
    path("<int:claim_id>/proof/", views.claim_proof_view, name="claim_proof"),
    path("<int:claim_id>/approve/", views.approve_claim_view, name="approve_claim"),
    path("<int:claim_id>/reject/", views.reject_claim_view, name="reject_claim"),
    path("<int:claim_id>/handover/", views.complete_handover_view, name="complete_handover"),
]
