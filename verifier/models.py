from django.db import models


class VerificationRun(models.Model):
    """Stores each Z3 contract verification run and any discovered counterexample."""

    class Status(models.TextChoices):
        SAT = "SAT", "SAT (Violated)"
        UNSAT = "UNSAT", "UNSAT (Verified)"
        UNKNOWN = "UNKNOWN", "Unknown"

    contract_name = models.CharField(max_length=100, default="bank_transfer")
    enforce_preconditions = models.BooleanField(default=True)
    status = models.CharField(max_length=20, choices=Status.choices)
    verified = models.BooleanField(default=False)
    counterexample = models.JSONField(null=True, blank=True)
    proved_invariants = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.contract_name} ({self.status}) @ {self.created_at:%Y-%m-%d %H:%M}"