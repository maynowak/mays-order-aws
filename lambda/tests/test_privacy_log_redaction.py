"""Privacy regression tests: exception text must not enter application logs."""

from __future__ import annotations

import contextlib
import io
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import index
import sqs_handler


MARKER = "SYNTHETIC-PII-MUST-NOT-BE-LOGGED"


class TestPrivacyLogRedaction(unittest.TestCase):
    def test_worker_top_level_exception_logs_type_only(self):
        output = io.StringIO()
        with patch.object(sqs_handler, "_process_order", side_effect=RuntimeError(MARKER)):
            with contextlib.redirect_stdout(output):
                sqs_handler.handler(
                    {"Records": [{"messageId": "synthetic-message", "body": json.dumps({
                        "orderId": "ord_synthetic", "status": "CONFIRMED",
                    })}]},
                    None,
                )
        self.assertNotIn(MARKER, output.getvalue())
        self.assertIn("RuntimeError", output.getvalue())

    def test_status_handler_exception_logs_type_only(self):
        output = io.StringIO()
        spec = SimpleNamespace(
            processing=False,
            handler=lambda *_args: (_ for _ in ()).throw(RuntimeError(MARKER)),
        )
        with (
            patch.object(sqs_handler, "_get_table_name", return_value="synthetic-table"),
            patch.object(sqs_handler, "_get_dynamodb_client", return_value=object()),
            patch.object(sqs_handler, "_read_item", return_value={"status": {"S": "PENDING"}}),
            patch.object(sqs_handler, "_resolve_order_type", return_value="synthetic"),
            patch.object(sqs_handler, "get_handler_spec", return_value=spec),
            patch.object(sqs_handler, "can_transition", return_value=True),
            contextlib.redirect_stdout(output),
        ):
            result = sqs_handler._process_order("ord_synthetic", "CONFIRMED", {})
        self.assertEqual(result, sqs_handler.OUTCOME_HANDLER_FAILED)
        self.assertNotIn(MARKER, output.getvalue())
        self.assertIn("RuntimeError", output.getvalue())

    def test_public_handler_unexpected_error_logs_type_only(self):
        output = io.StringIO()
        with (
            patch.dict("os.environ", {"ORDERS_TABLE": "synthetic-table"}),
            patch.object(index, "route_key", side_effect=RuntimeError(MARKER)),
            contextlib.redirect_stderr(output),
        ):
            response = index.handler({}, None)
        self.assertEqual(response["statusCode"], 500)
        self.assertNotIn(MARKER, output.getvalue())
        self.assertIn("RuntimeError", output.getvalue())

    def test_sqs_send_failure_logs_type_and_order_id_only(self):
        output = io.StringIO()

        class FailingSqs:
            def send_message(self, **_kwargs):
                raise RuntimeError(MARKER)

        with (
            patch.object(index, "SQS_QUEUE_URL", "https://sqs.example/synthetic"),
            patch.object(index, "_get_sqs_client", return_value=FailingSqs()),
            contextlib.redirect_stdout(output),
        ):
            sent = index._send_to_sqs("ord_synthetic")
        self.assertFalse(sent)
        self.assertNotIn(MARKER, output.getvalue())
        self.assertIn("RuntimeError", output.getvalue())
        self.assertIn("ord_synthetic", output.getvalue())

    def test_delivery_state_error_logs_type_only(self):
        output = io.StringIO()

        class FailingService:
            def mark_delivery_state(self, *_args):
                raise RuntimeError(MARKER)

        with contextlib.redirect_stdout(output):
            index._mark_delivery(FailingService(), "ord_synthetic", "FAILED")
        self.assertNotIn(MARKER, output.getvalue())
        self.assertIn("RuntimeError", output.getvalue())


if __name__ == "__main__":
    unittest.main()
