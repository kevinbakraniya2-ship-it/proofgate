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
    sender_bal = serializers.IntegerField(required=False, allow_null=True)
    receiver_bal = serializers.IntegerField(required=False, allow_null=True)
    amount = serializers.IntegerField(required=False, allow_null=True)

    def validate(self, attrs):
        vals = [attrs.get("sender_bal"), attrs.get("receiver_bal"), attrs.get("amount")]
        if any(v is not None for v in vals) and not all(v is not None for v in vals):
            raise serializers.ValidationError(
                "Provide all three of sender_bal, receiver_bal, and amount, or leave all blank."
            )
        return attrs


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