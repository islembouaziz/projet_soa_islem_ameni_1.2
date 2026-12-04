"""
SmartHome — SOAP/XML Bridge Service
Preserves and integrates with the existing Java JAX-WS SOAP service on port 7000.
"""

import xml.etree.ElementTree as ET
from typing import Dict, Any, Optional
import httpx
from xml.sax.saxutils import escape

from app.config import settings

SOAP_NS = "http://ws.houseiq.com/"


def _build_soap_predict_envelope(features: Dict[str, Any]) -> str:
    def element(name: str, key: str, default: Any) -> str:
        return f"<{name}>{escape(str(features.get(key, default)))}</{name}>"

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope
    xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
    xmlns:tns="{SOAP_NS}">
  <soapenv:Header/>
  <soapenv:Body>
    <tns:predictPrice>
      <tns:houseFeatures>
      {element('overallQual', 'OverallQual', 5)}
      {element('grLivArea', 'GrLivArea', 1500)}
      {element('totalBsmtSF', 'TotalBsmtSF', 800)}
      {element('yearBuilt', 'YearBuilt', 2000)}
      {element('yrSold', 'YrSold', 2010)}
      {element('garageCars', 'GarageCars', 2)}
      {element('fullBath', 'FullBath', 2)}
      {element('halfBath', 'HalfBath', 0)}
      {element('bsmtFullBath', 'BsmtFullBath', 0)}
      {element('bsmtHalfBath', 'BsmtHalfBath', 0)}
      {element('totRmsAbvGrd', 'TotRmsAbvGrd', 7)}
      {element('fireplaces', 'Fireplaces', 1)}
      {element('lotArea', 'LotArea', 8500)}
      {element('garageArea', 'GarageArea', 480)}
      {element('openPorchSF', 'OpenPorchSF', 40)}
      {element('woodDeckSF', 'WoodDeckSF', 0)}
      {element('neighborhood', 'Neighborhood', 'NAmes')}
      {element('msZoning', 'MSZoning', 'RL')}
      {element('houseStyle', 'HouseStyle', '1Story')}
      {element('exterQual', 'ExterQual', 'TA')}
      {element('kitchenQual', 'KitchenQual', 'TA')}
      {element('bsmtQual', 'BsmtQual', 'TA')}
      {element('foundation', 'Foundation', 'PConc')}
      {element('centralAir', 'CentralAir', 'Y')}
      {element('saleType', 'SaleType', 'WD')}
      {element('saleCondition', 'SaleCondition', 'Normal')}
      </tns:houseFeatures>
    </tns:predictPrice>
  </soapenv:Body>
</soapenv:Envelope>"""


def _build_soap_simple_envelope(operation: str) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope
    xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
    xmlns:tns="{SOAP_NS}">
  <soapenv:Header/>
  <soapenv:Body>
    <tns:{operation}/>
  </soapenv:Body>
</soapenv:Envelope>"""


async def check_soap_status() -> Dict[str, Any]:
    """Check if the Java JAX-WS SOAP service is reachable and return its status."""
    envelope = _build_soap_simple_envelope("getStatus")
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(
                settings.SOAP_SERVICE_URL,
                content=envelope.encode("utf-8"),
                headers={
                    "Content-Type": "text/xml; charset=utf-8",
                    "SOAPAction": "getStatus",
                },
            )
            resp.raise_for_status()
            root = ET.fromstring(resp.text)
            fault = next((elem for elem in root.iter() if elem.tag.endswith("Fault")), None)
            if fault is not None:
                raise RuntimeError("SOAP service returned a fault")
            status_text: Optional[str] = None
            for elem in root.iter():
                if elem.tag.endswith("statusReport") or elem.tag.endswith("return"):
                    status_text = elem.text
                    break
            return {
                "soap_reachable": True,
                "soap_url": settings.SOAP_SERVICE_URL,
                "wsdl_url": f"{settings.SOAP_SERVICE_URL}?wsdl",
                "raw_status": status_text or resp.text,
            }
    except Exception as exc:
        return {
            "soap_reachable": False,
            "soap_url": settings.SOAP_SERVICE_URL,
            "wsdl_url": f"{settings.SOAP_SERVICE_URL}?wsdl",
            "error": str(exc),
        }


async def call_soap_predict(features: Dict[str, Any]) -> Dict[str, Any]:
    """Call predictPrice on the Java JAX-WS SOAP service."""
    envelope = _build_soap_predict_envelope(features)
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            settings.SOAP_SERVICE_URL,
            content=envelope.encode("utf-8"),
            headers={
                "Content-Type": "text/xml; charset=utf-8",
                "SOAPAction": "predictPrice",
            },
        )
        resp.raise_for_status()
        root = ET.fromstring(resp.text)
        fault = next((elem for elem in root.iter() if elem.tag.endswith("Fault")), None)
        if fault is not None:
            raise RuntimeError("SOAP service returned a fault")
        predicted_val: Optional[float] = None
        for elem in root.iter():
            if elem.tag.endswith("predictedPrice") or elem.tag.endswith("return"):
                if elem.text:
                    predicted_val = float(elem.text)
                    break
        if predicted_val is None:
            raise ValueError("SOAP response did not contain a predicted price")
        return {
            "predicted_price": predicted_val,
            "source": "SOAP (JAX-WS Java Service)",
            "soap_xml_response": resp.text,
        }
