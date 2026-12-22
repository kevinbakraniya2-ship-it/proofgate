from django.urls import path

from .views import VerificationRunListView, VerifyContractView

urlpatterns = [
    path("verify/", VerifyContractView.as_view(), name="verify-contract"),
    path("runs/", VerificationRunListView.as_view(), name="verification-runs"),
]