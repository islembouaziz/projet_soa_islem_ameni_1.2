"""Evidence collection against unmodified source. Start SOAP on port 7000 first.

This is a diagnostic report, not a passing regression suite.
"""
import contextlib
import importlib.util
import io
import json
import sys
import warnings
from pathlib import Path
import xml.etree.ElementTree as ET

import httpx
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "analysis" / "evidence"
OUT.mkdir(parents=True, exist_ok=True)
result = {"python": sys.version, "source_modified": False}

def load_file(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

log = io.StringIO()
with contextlib.redirect_stdout(log), warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    rest = load_file("houseiq_rest_audit", ROOT / "rest-service/main.py")
result["model_load_log"] = log.getvalue()
result["model_load_warnings"] = sorted(set(str(w.message) for w in caught))
result["model_loaded"] = rest.pipeline is not None
client = TestClient(rest.app, raise_server_exceptions=False)
result["rest"] = {}
for method, path, body in [("GET", "/", None), ("POST", "/predict", {}), ("GET", "/stats", None)]:
    res = client.request(method, path, json=body)
    result["rest"][method + " " + path] = {"status": res.status_code, "body": res.json()}

# Direct validation checks do not depend on the ML model loading.
invalid = {"FirstFlrSF": -20, "SecondFlrSF": -10, "YearBuilt": 2020, "YrSold": 2006}
try:
    f = rest.HouseFeatures(**invalid)
    result["invalid_features_accepted"] = {"input": invalid, "house_age": f.YrSold - f.YearBuilt}
except Exception as e:
    result["invalid_features_rejected"] = str(e)

# Health response after a model load failure, isolated to this imported process.
rest.pipeline = None
result["no_model_health"] = {"root": client.get("/").json(), "predict_status": client.post("/predict", json={}).status_code}

test = load_file("houseiq_original_test", ROOT / "test-client/test_soa.py")
url = "http://localhost:7000/HousePriceService"
result["soap"] = {}
requests = {
    "original_predict": (test.build_soap_predict_request({}), "predictPrice"),
    "original_status": (test.build_soap_status_request(), "getStatus"),
    "contract_status": (test.build_soap_status_request(), '""'),
    "contract_predict": ('<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" xmlns:t="http://ws.houseiq.com/"><s:Body><t:predictPrice><houseFeatures><overallQual>7</overallQual></houseFeatures></t:predictPrice></s:Body></s:Envelope>', '""'),
}
for name, (body, action) in requests.items():
    try:
        res = httpx.post(url, content=body.encode(), headers={"Content-Type": "text/xml; charset=utf-8", "SOAPAction": action}, timeout=15)
        (OUT / (name + ".xml")).write_text(res.text, encoding="utf-8")
        root = ET.fromstring(res.content)
        fault = root.find(".//faultstring")
        result["soap"][name] = {"status": res.status_code, "fault": fault.text if fault is not None else None, "body": res.text}
    except Exception as e:
        result["soap"][name] = {"error": str(e)}

# Demonstrate what the existing script calls success, using its own function.
log = io.StringIO()
with contextlib.redirect_stdout(log):
    test.test_soap_predict("reproduction audit", {})
result["original_test_console"] = log.getvalue()
(OUT / "runtime.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({k: v for k, v in result.items() if k not in ["original_test_console", "model_load_warnings"]}, ensure_ascii=True, indent=2))
