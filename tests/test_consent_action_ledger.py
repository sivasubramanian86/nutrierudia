import unittest
from datetime import date, timedelta

from app.ledger import (
    ActionProposal,
    ApprovalRequired,
    ConsentActionLedger,
    ConsentDenied,
)


class ConsentActionLedgerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.ledger = ConsentActionLedger()
        self.child = "synthetic-child-01"

    def tearDown(self) -> None:
        self.ledger.close()

    def proposal(self, action_type: str = "health_referral", key: str = "request-1") -> ActionProposal:
        return ActionProposal(
            child_id=self.child,
            action_type=action_type,
            owner="caseworker-01",
            due_date=(date.today() + timedelta(days=7)).isoformat(),
            expected_benefit="human-reviewed follow-up",
            idempotency_key=key,
        )

    def test_health_scope_does_not_authorize_education_read(self) -> None:
        self.ledger.grant_demo_consent(self.child, "health")
        with self.assertRaises(ConsentDenied):
            self.ledger.authorize_read(self.child, "education", agent="LearnSentinel",
                                       purpose="education_review", tool="get_learning_history")
        event = self.ledger.audit_events()[-1]
        self.assertEqual("denied", event["approval_status"])
        self.assertEqual("consent_missing_withdrawn_expired_or_scope_invalid", event["reason_code"])

    def test_write_needs_matching_human_approval_and_is_idempotent(self) -> None:
        proposal = self.proposal()
        self.ledger.grant_demo_consent(self.child, "health")
        self.assertEqual(0, self.ledger.action_count())
        with self.assertRaises(ApprovalRequired):
            self.ledger.commit_approved_action(proposal, approval_id="missing", caseworker_id="caseworker-01")
        approval = self.ledger.approve_action(proposal, caseworker_id="caseworker-01")
        first = self.ledger.commit_approved_action(proposal, approval_id=approval, caseworker_id="caseworker-01")
        second = self.ledger.commit_approved_action(proposal, approval_id=approval, caseworker_id="caseworker-01")
        self.assertEqual(first, second)
        self.assertEqual(1, self.ledger.action_count())

    def test_consent_rechecked_inside_write_transaction(self) -> None:
        proposal = self.proposal()
        self.ledger.grant_demo_consent(self.child, "health")
        approval = self.ledger.approve_action(proposal, caseworker_id="caseworker-01")
        self.ledger.withdraw_demo_consent(self.child, "health")
        with self.assertRaises(ConsentDenied):
            self.ledger.commit_approved_action(proposal, approval_id=approval, caseworker_id="caseworker-01")
        self.assertEqual(0, self.ledger.action_count())
        self.assertEqual("denied", self.ledger.audit_events()[-1]["approval_status"])

    def test_scheme_action_requires_both_consent_scopes(self) -> None:
        proposal = self.proposal("scheme_review", "request-2")
        self.ledger.grant_demo_consent(self.child, "health")
        with self.assertRaises(ConsentDenied):
            self.ledger.approve_action(proposal, caseworker_id="caseworker-01")
        self.ledger.grant_demo_consent(self.child, "education")
        approval = self.ledger.approve_action(proposal, caseworker_id="caseworker-01")
        self.ledger.commit_approved_action(proposal, approval_id=approval, caseworker_id="caseworker-01")
        self.assertEqual(1, self.ledger.action_count())


if __name__ == "__main__":
    unittest.main()
