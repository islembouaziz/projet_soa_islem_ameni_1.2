"""
══════════════════════════════════════════════════════════════════
 HouseIQ — Script de test complet du cycle SOA

 Ce script teste toute la chaîne SOA :
   1. Test direct du service REST Python (FastAPI)
   2. Test des requêtes SOAP brutes (XML) via requests
   3. Affichage des réponses JSON et XML formatées

 Lancement :
   pip install requests
   python test-client/test_soa.py
══════════════════════════════════════════════════════════════════
"""

import requests
import json
import xml.dom.minidom

# ── Configuration ────────────────────────────────────────────────
REST_URL  = "http://localhost:8000"
SOAP_URL  = "http://localhost:7000/HousePriceService"
SOAP_NS   = "http://ws.houseiq.com/"

# ── Couleurs terminal ─────────────────────────────────────────────
GREEN  = "\033[92m"
BLUE   = "\033[94m"
YELLOW = "\033[93m"
RED    = "\033[91m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
RESET  = "\033[0m"

def header(title: str):
    print(f"\n{BOLD}{CYAN}{'═'*60}{RESET}")
    print(f"{BOLD}{CYAN}  {title}{RESET}")
    print(f"{BOLD}{CYAN}{'═'*60}{RESET}")

def ok(msg):  print(f"  {GREEN}[✓]{RESET} {msg}")
def err(msg): print(f"  {RED}[✗]{RESET} {msg}")
def info(msg):print(f"  {BLUE}[i]{RESET} {msg}")


# ══════════════════════════════════════════════════════════════════
#  PARTIE 1 — Tests REST (FastAPI Python)
# ══════════════════════════════════════════════════════════════════

def test_rest_status():
    header("TEST REST — GET /  (Statut du service)")
    try:
        r = requests.get(f"{REST_URL}/", timeout=5)
        r.raise_for_status()
        data = r.json()
        ok(f"HTTP {r.status_code} — Service REST opérationnel")
        print(json.dumps(data, indent=4, ensure_ascii=False))
    except Exception as e:
        err(f"Erreur : {e}")


def test_rest_predict(label: str, payload: dict):
    header(f"TEST REST — POST /predict  [{label}]")
    info(f"Payload envoyé :")
    print(json.dumps(payload, indent=4, ensure_ascii=False))

    try:
        r = requests.post(
            f"{REST_URL}/predict",
            json=payload,
            timeout=15
        )
        r.raise_for_status()
        data = r.json()
        ok(f"HTTP {r.status_code} — Prédiction reçue")
        print(f"\n{BOLD}  RÉPONSE JSON :{RESET}")
        print(json.dumps(data, indent=4, ensure_ascii=False))
        price = data.get("predicted_price", 0)
        print(f"\n  {BOLD}{GREEN}  → Prix prédit : ${price:,.2f}{RESET}")
    except Exception as e:
        err(f"Erreur : {e}")


def test_rest_stats():
    header("TEST REST — GET /stats  (Statistiques Dataset)")
    try:
        r = requests.get(f"{REST_URL}/stats", timeout=5)
        r.raise_for_status()
        ok(f"HTTP {r.status_code}")
        print(json.dumps(r.json(), indent=4, ensure_ascii=False))
    except Exception as e:
        err(f"Erreur : {e}")


def test_rest_neighborhoods():
    header("TEST REST — GET /neighborhoods")
    try:
        r = requests.get(f"{REST_URL}/neighborhoods", timeout=5)
        r.raise_for_status()
        data = r.json()
        ok(f"HTTP {r.status_code} — {len(data['neighborhoods'])} quartiers")
        print(f"  Quartiers : {', '.join(data['neighborhoods'][:10])}...")
    except Exception as e:
        err(f"Erreur : {e}")


def test_rest_budget(budget: float):
    header(f"TEST REST — GET /find-by-budget/{budget:,.0f}")
    try:
        r = requests.get(f"{REST_URL}/find-by-budget/{budget}", timeout=5)
        r.raise_for_status()
        data = r.json()
        ok(f"HTTP {r.status_code} — {data.get('count', 0)} maisons trouvées")
        print(json.dumps(data, indent=4, ensure_ascii=False))
    except Exception as e:
        err(f"Erreur : {e}")


# ══════════════════════════════════════════════════════════════════
#  PARTIE 2 — Tests SOAP (Requêtes XML brutes)
# ══════════════════════════════════════════════════════════════════

def build_soap_predict_request(features: dict) -> str:
    """Construit une enveloppe SOAP XML pour l'opération predictPrice."""
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope
    xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
    xmlns:tns="{SOAP_NS}">
  <soapenv:Header/>
  <soapenv:Body>
    <tns:houseFeatures>
      <overallQual>{features.get('overallQual', 5)}</overallQual>
      <grLivArea>{features.get('grLivArea', 1500)}</grLivArea>
      <totalBsmtSF>{features.get('totalBsmtSF', 800)}</totalBsmtSF>
      <yearBuilt>{features.get('yearBuilt', 2000)}</yearBuilt>
      <yrSold>{features.get('yrSold', 2010)}</yrSold>
      <garageCars>{features.get('garageCars', 2)}</garageCars>
      <fullBath>{features.get('fullBath', 2)}</fullBath>
      <halfBath>{features.get('halfBath', 0)}</halfBath>
      <bsmtFullBath>{features.get('bsmtFullBath', 0)}</bsmtFullBath>
      <bsmtHalfBath>{features.get('bsmtHalfBath', 0)}</bsmtHalfBath>
      <totRmsAbvGrd>{features.get('totRmsAbvGrd', 7)}</totRmsAbvGrd>
      <fireplaces>{features.get('fireplaces', 1)}</fireplaces>
      <lotArea>{features.get('lotArea', 8500)}</lotArea>
      <garageArea>{features.get('garageArea', 480)}</garageArea>
      <openPorchSF>{features.get('openPorchSF', 40)}</openPorchSF>
      <woodDeckSF>{features.get('woodDeckSF', 0)}</woodDeckSF>
      <neighborhood>{features.get('neighborhood', 'NAmes')}</neighborhood>
      <msZoning>{features.get('msZoning', 'RL')}</msZoning>
      <houseStyle>{features.get('houseStyle', '1Story')}</houseStyle>
      <exterQual>{features.get('exterQual', 'TA')}</exterQual>
      <kitchenQual>{features.get('kitchenQual', 'TA')}</kitchenQual>
      <bsmtQual>{features.get('bsmtQual', 'TA')}</bsmtQual>
      <foundation>{features.get('foundation', 'PConc')}</foundation>
      <centralAir>{features.get('centralAir', 'Y')}</centralAir>
      <saleType>{features.get('saleType', 'WD')}</saleType>
      <saleCondition>{features.get('saleCondition', 'Normal')}</saleCondition>
    </tns:houseFeatures>
  </soapenv:Body>
</soapenv:Envelope>"""


def build_soap_status_request() -> str:
    """Construit une enveloppe SOAP XML pour l'opération getStatus."""
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope
    xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
    xmlns:tns="{SOAP_NS}">
  <soapenv:Header/>
  <soapenv:Body>
    <tns:getStatus/>
  </soapenv:Body>
</soapenv:Envelope>"""


def test_soap_status():
    header("TEST SOAP — getStatus() — XML brut")
    soap_body = build_soap_status_request()
    info("Enveloppe SOAP envoyée :")
    print(soap_body)

    try:
        r = requests.post(
            SOAP_URL,
            data=soap_body.encode("utf-8"),
            headers={
                "Content-Type": "text/xml; charset=utf-8",
                "SOAPAction":   "getStatus"
            },
            timeout=10
        )
        ok(f"HTTP {r.status_code} — Réponse SOAP reçue")
        pretty = xml.dom.minidom.parseString(r.text).toprettyxml(indent="  ")
        print(f"\n{BOLD}  RÉPONSE SOAP/XML :{RESET}")
        print(pretty)
    except Exception as e:
        err(f"Erreur SOAP : {e}")


def test_soap_predict(label: str, features: dict):
    header(f"TEST SOAP — predictPrice() — XML brut  [{label}]")
    soap_body = build_soap_predict_request(features)

    info("Enveloppe SOAP/XML envoyée :")
    print(soap_body)

    try:
        r = requests.post(
            SOAP_URL,
            data=soap_body.encode("utf-8"),
            headers={
                "Content-Type": "text/xml; charset=utf-8",
                "SOAPAction":   "predictPrice"
            },
            timeout=30
        )
        ok(f"HTTP {r.status_code} — Réponse SOAP reçue")
        try:
            pretty = xml.dom.minidom.parseString(r.text).toprettyxml(indent="  ")
            print(f"\n{BOLD}  RÉPONSE SOAP/XML :{RESET}")
            print(pretty)
        except:
            print(r.text)

    except Exception as e:
        err(f"Erreur SOAP : {e}")


def test_wsdl():
    header("TEST SOAP — Récupération du WSDL")
    try:
        r = requests.get(f"{SOAP_URL}?wsdl", timeout=5)
        r.raise_for_status()
        ok(f"HTTP {r.status_code} — WSDL disponible ({len(r.text)} caractères)")
        # Afficher les 20 premières lignes
        lines = r.text.split('\n')[:20]
        print("\n".join(lines))
        print("  ...")
    except Exception as e:
        err(f"Erreur WSDL : {e}")


# ══════════════════════════════════════════════════════════════════
#  PROGRAMME PRINCIPAL
# ══════════════════════════════════════════════════════════════════

if __name__ == "__main__":

    print(f"\n{BOLD}{YELLOW}")
    print("╔══════════════════════════════════════════════════════════╗")
    print("║   HouseIQ — Tests SOA Complets                           ║")
    print("║   REST (FastAPI) + SOAP (JAX-WS) + ML (Random Forest)   ║")
    print("╚══════════════════════════════════════════════════════════╝")
    print(f"{RESET}")

    # ── PARTIE 1 : Tests REST ─────────────────────────────────────
    print(f"\n{BOLD}{BLUE}{'▓'*60}")
    print("  PARTIE 1 — SERVICE REST PYTHON (FastAPI)")
    print(f"{'▓'*60}{RESET}")

    test_rest_status()

    # Maison 1 : Moyenne
    test_rest_predict("Maison Standard", {
        "OverallQual": 6, "GrLivArea": 1600, "TotalBsmtSF": 800,
        "YearBuilt": 2000, "YrSold": 2010, "GarageCars": 2,
        "FullBath": 2, "HalfBath": 0, "BsmtFullBath": 0, "BsmtHalfBath": 0,
        "TotRmsAbvGrd": 7, "Fireplaces": 1, "LotArea": 8000,
        "GarageArea": 400, "OpenPorchSF": 30, "WoodDeckSF": 0,
        "EnclosedPorch": 0, "ScreenPorch": 0, "SSSnPorch": 0,
        "Neighborhood": "NAmes", "MSZoning": "RL",
        "HouseStyle": "1Story", "ExterQual": "TA", "KitchenQual": "TA",
        "BsmtQual": "TA", "Foundation": "PConc", "CentralAir": "Y",
        "SaleType": "WD", "SaleCondition": "Normal"
    })

    # Maison 2 : Luxe
    test_rest_predict("Maison de Luxe", {
        "OverallQual": 10, "GrLivArea": 4000, "TotalBsmtSF": 2000,
        "YearBuilt": 2015, "YrSold": 2020, "GarageCars": 3,
        "FullBath": 4, "HalfBath": 1, "BsmtFullBath": 1, "BsmtHalfBath": 0,
        "TotRmsAbvGrd": 12, "Fireplaces": 3, "LotArea": 15000,
        "GarageArea": 900, "OpenPorchSF": 100, "WoodDeckSF": 200,
        "EnclosedPorch": 0, "ScreenPorch": 0, "SSSnPorch": 0,
        "Neighborhood": "NridgHt", "MSZoning": "RL",
        "HouseStyle": "2Story", "ExterQual": "Ex", "KitchenQual": "Ex",
        "BsmtQual": "Ex", "Foundation": "PConc", "CentralAir": "Y",
        "SaleType": "WD", "SaleCondition": "Normal"
    })

    # Maison 3 : Budget
    test_rest_predict("Petit Budget", {
        "OverallQual": 4, "GrLivArea": 900, "TotalBsmtSF": 400,
        "YearBuilt": 1970, "YrSold": 2008, "GarageCars": 1,
        "FullBath": 1, "HalfBath": 0, "BsmtFullBath": 0, "BsmtHalfBath": 0,
        "TotRmsAbvGrd": 5, "Fireplaces": 0, "LotArea": 5000,
        "GarageArea": 200, "OpenPorchSF": 0, "WoodDeckSF": 0,
        "EnclosedPorch": 0, "ScreenPorch": 0, "SSSnPorch": 0,
        "Neighborhood": "BrkSide", "MSZoning": "RM",
        "HouseStyle": "1Story", "ExterQual": "Fa", "KitchenQual": "Fa",
        "BsmtQual": "Fa", "Foundation": "BrkTil", "CentralAir": "N",
        "SaleType": "WD", "SaleCondition": "Normal"
    })

    test_rest_stats()
    test_rest_neighborhoods()
    test_rest_budget(180000)
    test_rest_budget(350000)

    # ── PARTIE 2 : Tests SOAP ─────────────────────────────────────
    print(f"\n{BOLD}{BLUE}{'▓'*60}")
    print("  PARTIE 2 — SERVICE SOAP JAVA (JAX-WS)")
    print("  (Nécessite que le serveur Java soit lancé)")
    print(f"{'▓'*60}{RESET}")

    test_wsdl()
    test_soap_status()

    test_soap_predict("Maison Standard", {
        "overallQual": 6, "grLivArea": 1600, "totalBsmtSF": 800,
        "yearBuilt": 2000, "yrSold": 2010, "garageCars": 2,
        "fullBath": 2, "neighborhood": "NAmes", "exterQual": "TA"
    })

    test_soap_predict("Maison Luxe", {
        "overallQual": 10, "grLivArea": 4000, "totalBsmtSF": 2000,
        "yearBuilt": 2015, "yrSold": 2020, "garageCars": 3,
        "fullBath": 4, "neighborhood": "NridgHt", "exterQual": "Ex"
    })

    print(f"\n{BOLD}{GREEN}{'═'*60}")
    print("  ✓ Tous les tests terminés !")
    print(f"{'═'*60}{RESET}\n")

