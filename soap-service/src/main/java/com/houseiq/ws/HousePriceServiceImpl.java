package com.houseiq.ws;

import jakarta.jws.WebService;
import java.io.OutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;

/**
 * ══════════════════════════════════════════════════════════════════
 *  HouseIQ — Implémentation du Service SOAP (Skeleton côté serveur)
 *
 *  Rôle du Skeleton JAX-WS :
 *   1. Reçoit le message SOAP/XML du client (via le Proxy côté client)
 *   2. Désérialise le XML → objet Java HousePricePrediction
 *   3. Appelle le service REST Python (FastAPI) sur http://localhost:8000
 *   4. Reçoit la réponse JSON → extrait le prix prédit
 *   5. Re-sérialise en SOAP/XML et renvoie au client
 * ══════════════════════════════════════════════════════════════════
 */
@WebService(
    serviceName      = "HousePriceService",
    portName         = "HousePricePort",
    endpointInterface = "com.houseiq.ws.HousePriceService",
    targetNamespace  = "http://ws.houseiq.com/"
)
public class HousePriceServiceImpl implements HousePriceService {

    // URL du service REST Python (FastAPI)
    private static final String REST_BASE_URL = "http://localhost:8000";

    /**
     * ─── MÉTHODE PRINCIPALE ───────────────────────────────────────
     * Prédit le prix en déléguant au service REST Python.
     */
    @Override
    public double predictPrice(HousePricePrediction features) {
        try {
            System.out.println("[SOAP Skeleton] predictPrice() appelé");
            System.out.println("  → OverallQual : " + features.getOverallQual());
            System.out.println("  → GrLivArea   : " + features.getGrLivArea());
            System.out.println("  → YearBuilt   : " + features.getYearBuilt());

            // ── Construire le JSON pour le service REST Python ──
            String jsonBody = buildJsonBody(features);
            System.out.println("[SOAP] Envoi JSON → REST Python : " + jsonBody);

            // ── Appel HTTP POST vers FastAPI ──
            String jsonResponse = callRestService(REST_BASE_URL + "/predict", jsonBody);
            System.out.println("[SOAP] Réponse REST reçue : " + jsonResponse);

            // ── Extraire predicted_price du JSON ──
            double price = extractPredictedPrice(jsonResponse);
            System.out.println("[SOAP] Prix prédit : $" + price);

            return price;

        } catch (Exception e) {
            System.err.println("[SOAP ERROR] " + e.getMessage());
            throw new RuntimeException("Erreur lors de la prédiction : " + e.getMessage(), e);
        }
    }

    /**
     * ─── STATUT DU SERVICE ────────────────────────────────────────
     */
    @Override
    public String getStatus() {
        try {
            String restStatus = callRestService(REST_BASE_URL + "/", null);
            return "{ \"soap_service\": \"UP\", \"rest_service\": \"UP\", "
                 + "\"rest_response\": " + restStatus + " }";
        } catch (Exception e) {
            return "{ \"soap_service\": \"UP\", \"rest_service\": \"DOWN\", "
                 + "\"error\": \"" + e.getMessage() + "\" }";
        }
    }

    /**
     * ─── STATISTIQUES DU DATASET ──────────────────────────────────
     */
    @Override
    public String getDatasetStats() {
        try {
            return callRestService(REST_BASE_URL + "/stats", null);
        } catch (Exception e) {
            return "{ \"error\": \"" + e.getMessage() + "\" }";
        }
    }

    // ══════════════════════════════════════════════════════════════
    //  MÉTHODES PRIVÉES UTILITAIRES
    // ══════════════════════════════════════════════════════════════

    /**
     * Construit le corps JSON à envoyer au service REST Python.
     * Correspond exactement au modèle Pydantic HouseFeatures de FastAPI.
     */
    private String buildJsonBody(HousePricePrediction f) {
        return "{"
            + "\"OverallQual\":"   + f.getOverallQual()   + ","
            + "\"GrLivArea\":"     + f.getGrLivArea()     + ","
            + "\"TotalBsmtSF\":"   + f.getTotalBsmtSF()   + ","
            + "\"YearBuilt\":"     + f.getYearBuilt()     + ","
            + "\"YrSold\":"        + f.getYrSold()        + ","
            + "\"GarageCars\":"    + f.getGarageCars()    + ","
            + "\"FullBath\":"      + f.getFullBath()      + ","
            + "\"HalfBath\":"      + f.getHalfBath()      + ","
            + "\"BsmtFullBath\":"  + f.getBsmtFullBath()  + ","
            + "\"BsmtHalfBath\":"  + f.getBsmtHalfBath()  + ","
            + "\"TotRmsAbvGrd\":"  + f.getTotRmsAbvGrd()  + ","
            + "\"Fireplaces\":"    + f.getFireplaces()    + ","
            + "\"LotArea\":"       + f.getLotArea()       + ","
            + "\"GarageArea\":"    + f.getGarageArea()    + ","
            + "\"OpenPorchSF\":"   + f.getOpenPorchSF()   + ","
            + "\"WoodDeckSF\":"    + f.getWoodDeckSF()    + ","
            + "\"EnclosedPorch\":0,"
            + "\"ScreenPorch\":0,"
            + "\"SSSnPorch\":0,"
            + "\"Neighborhood\":\"" + f.getNeighborhood()  + "\","
            + "\"MSZoning\":\""     + f.getMsZoning()      + "\","
            + "\"HouseStyle\":\""   + f.getHouseStyle()    + "\","
            + "\"ExterQual\":\""    + f.getExterQual()     + "\","
            + "\"KitchenQual\":\""  + f.getKitchenQual()   + "\","
            + "\"BsmtQual\":\""     + f.getBsmtQual()      + "\","
            + "\"Foundation\":\""   + f.getFoundation()    + "\","
            + "\"CentralAir\":\""   + f.getCentralAir()    + "\","
            + "\"SaleType\":\""     + f.getSaleType()      + "\","
            + "\"SaleCondition\":\"" + f.getSaleCondition() + "\""
            + "}";
    }

    /**
     * Appelle le service REST Python via HTTP.
     * - GET si jsonBody est null
     * - POST si jsonBody est fourni
     */
    private String callRestService(String urlStr, String jsonBody) throws Exception {
        URL url = new URL(urlStr);
        HttpURLConnection conn = (HttpURLConnection) url.openConnection();
        conn.setConnectTimeout(10000);
        conn.setReadTimeout(30000);

        if (jsonBody != null) {
            // POST avec corps JSON
            conn.setRequestMethod("POST");
            conn.setRequestProperty("Content-Type", "application/json; charset=UTF-8");
            conn.setRequestProperty("Accept", "application/json");
            conn.setDoOutput(true);

            byte[] bodyBytes = jsonBody.getBytes(StandardCharsets.UTF_8);
            conn.setRequestProperty("Content-Length", String.valueOf(bodyBytes.length));

            try (OutputStream os = conn.getOutputStream()) {
                os.write(bodyBytes);
                os.flush();
            }
        } else {
            // GET
            conn.setRequestMethod("GET");
            conn.setRequestProperty("Accept", "application/json");
        }

        int code = conn.getResponseCode();
        InputStream is = (code >= 200 && code < 300)
            ? conn.getInputStream()
            : conn.getErrorStream();

        String response = new String(is.readAllBytes(), StandardCharsets.UTF_8);
        conn.disconnect();

        if (code < 200 || code >= 300) {
            throw new RuntimeException("HTTP " + code + " : " + response);
        }
        return response;
    }

    /**
     * Parse simple du JSON pour extraire predicted_price.
     * (Évite une dépendance externe JSON dans ce service minimal.)
     */
    private double extractPredictedPrice(String json) {
        // JSON: {"predicted_price": 185432.75, "summary": {...}}
        String key = "\"predicted_price\":";
        int idx = json.indexOf(key);
        if (idx == -1) {
            throw new RuntimeException("Clé 'predicted_price' introuvable dans : " + json);
        }
        int start = idx + key.length();
        // Avancer pour ignorer espaces
        while (start < json.length() && Character.isWhitespace(json.charAt(start))) start++;

        int end = start;
        while (end < json.length() && (Character.isDigit(json.charAt(end))
               || json.charAt(end) == '.' || json.charAt(end) == '-')) end++;

        return Double.parseDouble(json.substring(start, end));
    }
}

