"""Transport tests use synthetic JPEG bytes and a test writer, NOT a model."""
import base64
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import time
import unittest
from action_interface import wait_or_release
from interactive import FilePolicy


def raw_observation():
    return json.dumps({"task":"test","camera_jpeg_base64":[base64.b64encode(b"first").decode(),
        base64.b64encode(b"second").decode()],"hand_tip_xyz_m":[[0,0,0],[1,0,0]],
        "control_step":0,"last_action":json.loads(wait_or_release().to_json())})


class InteractiveTest(unittest.TestCase):
    def test_atomic_exchange(self):
        with TemporaryDirectory() as d:
            exchange=Path(d)/"exchange"
            p=FilePolicy(exchange,decision_timeout=2,total_timeout=5,max_decisions=1)
            q=exchange/"request-000"
            def answer():
                until=time.monotonic()+2
                while not (q/"READY").exists() and time.monotonic()<until:
                    time.sleep(.01)
                (q/"pending").write_text(wait_or_release(True).to_json())
                (q/"pending").rename(q/"action.json")
            t=Thread(target=answer)
            t.start()
            try:
                self.assertEqual(p(raw_observation()),wait_or_release(True).to_json())
            finally:
                t.join()
            public=json.loads((q/"observation.json").read_text())
            self.assertEqual(public["camera_files"],["camera0.jpg","camera1.jpg"])
            self.assertNotIn("camera_jpeg_base64",public)
            self.assertEqual((q/"camera0.jpg").read_bytes(),b"first")
            self.assertEqual(len(p.trace),1)
            with self.assertRaises(ValueError):
                p(raw_observation())

    def test_timeout(self):
        with TemporaryDirectory() as d:
            p=FilePolicy(Path(d)/"exchange",decision_timeout=.02,total_timeout=2)
            with self.assertRaisesRegex(ValueError,"timed out"):
                p(raw_observation())
            self.assertEqual(p.trace,[])


if __name__=="__main__":unittest.main()
