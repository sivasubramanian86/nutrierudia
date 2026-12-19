import unittest
from types import SimpleNamespace

from app.agents.consent_guardian import before_tool_callback
from app.ledger import ConsentActionLedger


class ConsentGuardianTests(unittest.TestCase):
    def setUp(self) -> None:
        self.ledger = ConsentActionLedger()
        self.ledger.grant_demo_consent("child-1", "health")

    def tearDown(self) -> None:
        self.ledger.close()

    def test_child_read_requires_scope_consent(self) -> None:
        # Isolate callback singleton from filesystem and use in-memory fixture.
        import app.agents.consent_guardian as guardian
        original = guardian._local_ledger
        guardian._local_ledger = lambda: self.ledger
        try:
            tool = SimpleNamespace(name="get_child_learning_risk")
            context = SimpleNamespace(agent_name="learning_analyst")
            denied = before_tool_callback(tool, {"child_id": "child-1", "purpose": "education_case_review"}, context)
            self.assertEqual("denied", denied["status"])
            tool.name = "get_child_nutrition_risk"
            self.assertIsNone(before_tool_callback(tool, {"child_id": "child-1", "purpose": "health_case_review"}, context))
        finally:
            guardian._local_ledger = original

    def test_write_tool_is_never_available_to_agent(self) -> None:
        import app.agents.consent_guardian as guardian
        original = guardian._local_ledger
        guardian._local_ledger = lambda: self.ledger
        try:
            result = before_tool_callback(
                SimpleNamespace(name="record_case_action"), {"purpose": "case_coordination"},
                SimpleNamespace(agent_name="nutrition_analyst"),
            )
            self.assertEqual("denied", result["status"])
        finally:
            guardian._local_ledger = original


if __name__ == "__main__":
    unittest.main()
