from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import VerificationRun
from .serializers import VerificationRunSerializer, VerifyRequestSerializer
from .services import run_contract_verification


class VerifyContractView(APIView):
    """Run Z3 verification for a contract and persist the result."""

    def post(self, request):
        serializer = VerifyRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = run_contract_verification(
            contract_name=serializer.validated_data["contract_name"],
            enforce_preconditions=serializer.validated_data["enforce_preconditions"],
            sender_bal=serializer.validated_data.get("sender_bal"),
            receiver_bal=serializer.validated_data.get("receiver_bal"),
            amount=serializer.validated_data.get("amount"),
        )

        run = VerificationRun.objects.create(
            contract_name=result["contract_name"],
            enforce_preconditions=result["enforce_preconditions"],
            status=result["status"],
            verified=result["verified"],
            counterexample=result["counterexample"],
            proved_invariants=result["proved_invariants"],
        )

        payload = VerificationRunSerializer(run).data
        payload["assumptions_note"] = result["assumptions_note"]
        return Response(payload, status=status.HTTP_201_CREATED)


class VerificationRunListView(generics.ListAPIView):
    """List past contract verification runs."""

    queryset = VerificationRun.objects.all()
    serializer_class = VerificationRunSerializer


@ensure_csrf_cookie
def home(request):
    """Render the ProofGate verification dashboard."""
    return render(request, "verifier/index.html")