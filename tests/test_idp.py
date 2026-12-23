import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from idp import recognize, render


class PreviewTest(unittest.TestCase):
    def test_aliases(self):
        result = recognize("Scaffold a Python HTTP service named billing-api in development.")
        self.assertEqual((result["template"],result["environment"]),("python-http","dev"))

    def test_refuse(self):
        for request in ("create a python api named ok-api for production",
                        "create a python api named ../x for dev",
                        "build a node web service named new-api in dev",
                        "build a python node api named new-api in dev",
                        "create a public python api named api-dev for dev",
                        "build a python api named good-api in staging; deploy it",
                        "build a python api named good-api in staging and use aws keys"):
            with self.subTest(request=request),self.assertRaises(ValueError):
                recognize(request)

    def test_review_only_kubernetes(self):
        files = render(recognize("preview a python api named app-test for staging"))
        deployment, service = json.loads(files["kubernetes.json"])["items"]
        pod = deployment["spec"]["template"]["spec"]
        self.assertEqual(deployment["spec"]["replicas"],0)
        self.assertFalse(pod["automountServiceAccountToken"])
        self.assertTrue(pod["securityContext"]["runAsNonRoot"])
        self.assertEqual(pod["containers"][0]["imagePullPolicy"],"Never")
        self.assertEqual(pod["containers"][0]["securityContext"]["capabilities"]["drop"],["ALL"])
        self.assertEqual(service["spec"]["type"],"ClusterIP")
        self.assertEqual(service["spec"]["selector"],deployment["spec"]["selector"]["matchLabels"])

    def test_no_external_terraform_provider(self):
        tf = json.loads(render(recognize("build python api named app-test for dev"))["main.tf.json"])
        self.assertNotIn("required_providers",tf["terraform"])
        self.assertEqual(list(tf["resource"]),["terraform_data"])

    def test_output_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)/"review"
            cmd = [sys.executable,"idp.py","build a python api named app-test for dev","--out",str(target)]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            self.assertEqual(len(list(target.iterdir())),5)
            previous = (target/"review.json").read_bytes()
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
            self.assertEqual(previous,(target/"review.json").read_bytes())

    def test_rejected_request_leaves_no_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)/"review"
            command = [sys.executable,"idp.py","deploy to production","--out",str(target)]
            self.assertEqual(subprocess.run(command,capture_output=True).returncode,2)
            self.assertFalse(target.exists())
