package fr.calceo.ws;

import com.google.gson.Gson;
import com.google.gson.JsonObject;
import jakarta.jws.WebService;
import java.math.BigDecimal;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

@WebService(serviceName = "CalculatorService", portName = "CalculatorPort",
            endpointInterface = "fr.calceo.ws.CalculatorService", targetNamespace = "https://calceo.fr/ws/")
public class CalculatorServiceImpl implements CalculatorService {
    private final String restUrl;
    private final Gson json = new Gson();
    private final HttpClient client = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1)
        .connectTimeout(Duration.ofSeconds(2)).build();
    public CalculatorServiceImpl(String restUrl) { this.restUrl = restUrl; }
    private record Request(String a, String b, String operation) {}

    private String call(String path, String body) throws CalculationFault {
        try {
            HttpRequest.Builder request = HttpRequest.newBuilder(URI.create(restUrl + path))
                .timeout(Duration.ofSeconds(5)).header("Accept", "application/json");
            if (body == null) request.GET();
            else request.header("Content-Type", "application/json").POST(HttpRequest.BodyPublishers.ofString(body));
            HttpResponse<String> response = client.send(request.build(), HttpResponse.BodyHandlers.ofString());
            if (response.statusCode() >= 400) {
                JsonObject error = json.fromJson(response.body(), JsonObject.class);
                if (error != null && error.has("detail") && error.get("detail").isJsonObject()) {
                    JsonObject detail = error.getAsJsonObject("detail");
                    if (detail.has("code") && detail.has("message"))
                        throw new CalculationFault(detail.get("code").getAsString(), detail.get("message").getAsString());
                }
                throw new CalculationFault("INVALID_INPUT", "Vérifiez les nombres et l’opération demandée.");
            }
            return response.body();
        } catch (CalculationFault e) { throw e;
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new CalculationFault("INTERRUPTED", "Le calcul a été interrompu.");
        } catch (Exception e) {
            throw new CalculationFault("REST_UNAVAILABLE", "Le service de calcul Python est indisponible.");
        }
    }

    @Override public CalculationResult calculate(BigDecimal a, BigDecimal b, String operation) throws CalculationFault {
        if (a == null || b == null || operation == null)
            throw new CalculationFault("INVALID_INPUT", "Deux nombres et une opération sont nécessaires.");
        String body = json.toJson(new Request(a.toPlainString(), b.toPlainString(), operation));
        String response = call("/calculate", body);
        try {
            CalculationResult result = json.fromJson(response, CalculationResult.class);
            if (result == null || result.getValue() == null || result.getExpression() == null)
                throw new IllegalArgumentException("Incomplete response");
            new BigDecimal(result.getValue());
            return result;
        } catch (Exception e) {
            throw new CalculationFault("INVALID_RESPONSE", "Le service de calcul a renvoyé une réponse invalide.");
        }
    }

    @Override public String getStatus() throws CalculationFault {
        try {
            JsonObject health = json.fromJson(call("/health", null), JsonObject.class);
            if (!"ready".equals(health.get("status").getAsString()))
                throw new CalculationFault("REST_UNAVAILABLE", "Le service de calcul n’est pas prêt.");
            return "READY";
        } catch (CalculationFault e) { throw e;
        } catch (Exception e) { throw new CalculationFault("INVALID_RESPONSE", "Statut du service illisible."); }
    }
}
