import json
import logging
import tempfile
import unittest
from pathlib import Path
from honeysec.events import normalize, SafeEventHandler, resolve_peer
from honeysec.dashboard import read_events

class EventsTests(unittest.TestCase):
    def test_credentials_and_untrusted_fields_are_removed(self):
        marker = "never-persist-THIS-credential"
        raw = {"logtype":4002, "src_host":"192.0.2.12", "src_port":54321,
               "dst_host":"192.0.2.4", "dst_port":2222,
               "logdata":{"USERNAME":marker,"PASSWORD":marker}, "other":marker}
        result = normalize(raw)
        self.assertEqual(result["event_type"], "login_attempt")
        self.assertEqual(result["source_port"], 54321)
        self.assertNotIn(marker, json.dumps(result))
        self.assertNotIn("logdata", result)
    def test_invalid_addresses_and_ports_are_not_retained(self):
        result = normalize({"logtype":2000,"src_host":"<script>","src_port":True,
                            "dst_host":"bad", "dst_port":70000})
        self.assertIsNone(result["source_ip"])
        self.assertIsNone(result["source_port"])
        self.assertIsNone(result["destination_ip"])
        self.assertIsNone(result["destination_port"])
    def test_unknown_event_is_ignored(self):
        for item in ({}, {"logtype":1001}, {"logtype":"2000"}, {"logtype":[]}, []):
            self.assertIsNone(normalize(item))
    def test_handler_persists_only_sanitized_event(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)/"events.jsonl"
            handler = SafeEventHandler(p)
            try:
                payload = {"logtype":3001,"logdata":{"PASSWORD":"NEVER_SAVE_ME"}}
                handler.emit(logging.LogRecord("test", 30, "", 1, json.dumps(payload), (), None))
                handler.emit(logging.LogRecord("test", 30, "", 1, "not valid JSON", (), None))
            finally:
                handler.close()
            self.assertNotIn("NEVER_SAVE_ME", p.read_text())
            self.assertEqual(len(read_events(p)), 1)
            self.assertEqual(read_events(p)[0]["service"], "http")
    def test_ingress_resolves_observed_peer_and_fails_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            mapping = p / "192.0.2.20-34567.json"
            mapping.write_text(json.dumps({"source_ip":"192.0.2.10", "source_port":56789}))
            self.assertEqual(resolve_peer("192.0.2.20",34567,p), ("192.0.2.10",56789,"ingress"))
            mapping.write_text(json.dumps({"source_ip":"<script>", "source_port":56789}))
            self.assertEqual(resolve_peer("192.0.2.20",34567,p), ("192.0.2.20",34567,"direct"))
    def test_rotation_reading_newest_first(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)/"events.jsonl"
            older = normalize({"logtype":2000})
            newer = normalize({"logtype":4002})
            Path(str(p)+".1").write_text(json.dumps(older)+"\n")
            p.write_text(json.dumps(newer)+"\n"+"bad line\n")
            self.assertEqual([e["event_id"] for e in read_events(p)], [newer["event_id"],older["event_id"]])
            self.assertEqual(len(read_events(p, limit=1)), 1)

if __name__ == "__main__":
    unittest.main()
