from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import VerificationRun


class VerifyContractAPITests(APITestCase):
    """End-to-end API tests for ProofGate Z3 verification endpoints."""

    def test_verify_flawed_model_returns_sat_counterexample(self):
        url = reverse("verify-contract")
        response = self.client.post(
            url,
            {"contract_name": "bank_transfer", "enforce_preconditions": False},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], "SAT")
        self.assertFalse(response.data["verified"])
        self.assertIsNotNone(response.data["counterexample"])
        self.assertEqual(VerificationRun.objects.count(), 1)

    def test_verify_corrected_model_returns_unsat_verified(self):
        url = reverse("verify-contract")
        response = self.client.post(
            url,
            {"contract_name": "bank_transfer", "enforce_preconditions": True},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], "UNSAT")
        self.assertTrue(response.data["verified"])
        self.assertIsNone(response.data["counterexample"])
        self.assertEqual(len(response.data["proved_invariants"]), 3)
        self.assertEqual(VerificationRun.objects.count(), 1)

    def test_verify_invalid_contract_returns_400(self):
        url = reverse("verify-contract")
        response = self.client.post(
            url,
            {"contract_name": "unknown_contract", "enforce_preconditions": True},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_list_verification_runs(self):
        verify_url = reverse("verify-contract")
        self.client.post(
            verify_url,
            {"contract_name": "bank_transfer", "enforce_preconditions": True},
            format="json",
        )

        runs_url = reverse("verification-runs")
        response = self.client.get(runs_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["status"], "UNSAT")

    def test_verify_custom_valid_transfer_passes(self):
        url = reverse("verify-contract")
        response = self.client.post(
            url,
            {
                "contract_name": "bank_transfer",
                "enforce_preconditions": True,
                "sender_bal": 500,
                "receiver_bal": 100,
                "amount": 200,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data["verified"])
        self.assertEqual(response.data["status"], "UNSAT")

    def test_verify_custom_insufficient_balance_fails(self):
        url = reverse("verify-contract")
        response = self.client.post(
            url,
            {
                "contract_name": "bank_transfer",
                "enforce_preconditions": True,
                "sender_bal": 500,
                "receiver_bal": 100,
                "amount": 700,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertFalse(response.data["verified"])
        self.assertEqual(response.data["status"], "SAT")
        self.assertEqual(response.data["counterexample"]["new_sender"], -200)