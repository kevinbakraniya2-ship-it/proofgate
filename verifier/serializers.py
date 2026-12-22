from rest_framework import serializers

from .models import VerificationRun
from .services import CONTRACTS


class VerifyRequestSerializer(serializers.Serializer):
    """Validates incoming contract verification requests."""

    contract_name = serializers.ChoiceField(
        choices=list(CONTRACTS.keys()),
        default="bank_transfer",
    )
    enforce_preconditions = serializers.BooleanField(default=True)


class VerificationRunSerializer(serializers.ModelSerializer):
    """Serializes persisted VerificationRun records."""

    class Meta:
        model = VerificationRun
        fields = (
            "id",
            "contract_name",
            "enforce_preconditions",
            "status",
            "verified",
            "counterexample",
            "proved_invariants",
            "created_at",
        )