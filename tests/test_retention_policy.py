import unittest
from datetime import datetime, timedelta, timezone

from security.retention_policy import PolicyError, calculate_deadline


class RetentionPolicyTests(unittest.TestCase):
    def setUp(self):
        self.rules = {"example": {"trigger": "closed", "duration_seconds": 3600}}
        self.start = datetime(2026, 1, 1, tzinfo=timezone.utc)

    def calculate(self, **overrides):
        args = dict(rules=self.rules, data_class="example", start_event="closed",
                    started_at=self.start, now=self.start)
        args.update(overrides)
        return calculate_deadline(**args)

    def test_no_policy_has_no_default_deadline(self):
        result = self.calculate(rules={}, data_class="unknown")
        self.assertEqual(result["status"], "NOT_CONFIGURED")
        self.assertIsNone(result["deadline"])
        self.assertFalse(result["execution_authorized"])

    def test_invalid_durations_rejected(self):
        for duration in (0, -1, 1.5, True, "1"):
            with self.subTest(duration=duration), self.assertRaises(PolicyError):
                self.calculate(rules={"example": {"trigger": "closed", "duration_seconds": duration}})

    def test_malformed_or_ambiguous_rule_rejected(self):
        with self.assertRaises(PolicyError):
            self.calculate(rules={"example": {"trigger": "closed", "duration_seconds": 10,
                                               "fallback": 30}})

    def test_unknown_start_event_rejected(self):
        with self.assertRaises(PolicyError):
            self.calculate(start_event="first_access")

    def test_exemption_requires_reason_and_is_auditable_metadata(self):
        with self.assertRaises(PolicyError):
            self.calculate(exemption={})
        result = self.calculate(exemption={"reason": "legal hold", "reference": "case-42"})
        self.assertEqual(result["status"], "EXEMPT")
        self.assertEqual(result["exemption_audit"], {"reason": "legal hold", "reference": "case-42"})
        self.assertIsNone(result["deadline"])
        self.assertFalse(result["execution_authorized"])

    def test_due_boundary_and_not_due(self):
        self.assertEqual(self.calculate()["status"], "NOT_DUE")
        result = self.calculate(now=self.start + timedelta(seconds=3600))
        self.assertEqual(result["status"], "DUE")
        self.assertTrue(result["due"])
        self.assertFalse(result["execution_authorized"])

    def test_timezone_normalization_and_idempotency(self):
        local_start = datetime(2026, 1, 1, 1, tzinfo=timezone(timedelta(hours=1)))
        args = dict(rules=self.rules, data_class="example", start_event="closed",
                    started_at=local_start, now=self.start + timedelta(hours=1))
        first = calculate_deadline(**args)
        second = calculate_deadline(**args)
        self.assertEqual(first, second)
        self.assertEqual(first["deadline"], "2026-01-01T01:00:00+00:00")
        self.assertEqual(first["status"], "DUE")

    def test_naive_datetime_fails_closed(self):
        with self.assertRaises(PolicyError):
            self.calculate(started_at=datetime(2026, 1, 1))

    def test_timezone_conversion_overflow_fails_closed_as_policy_error(self):
        extreme_start = datetime(
            9999, 12, 31, 23, 59, 50,
            tzinfo=timezone(timedelta(hours=-5)),
        )
        with self.subTest("timezone-conversion"):
            with self.assertRaises(PolicyError):
                self.calculate(
                    rules={"example": {"trigger": "closed", "duration_seconds": 1}},
                    started_at=extreme_start,
                )
        with self.subTest("duration-addition"):
            with self.assertRaises(PolicyError):
                self.calculate(
                    started_at=datetime(9999, 12, 31, 23, 59, 50, tzinfo=timezone.utc),
                )


if __name__ == "__main__":
    unittest.main()
