package fr.calceo.ws;

import com.google.gson.JsonObject;
import com.google.gson.Gson;
import jakarta.xml.ws.Service;
import jakarta.xml.ws.BindingProvider;
import javax.xml.namespace.QName;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.math.BigDecimal;

public class CalculatorClient {
    public static void main(String[] args) throws Exception {
        HttpResponse<String> response = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build().send(
            HttpRequest.newBuilder(URI.create(CalculatorServer.restUrl()+"/registry/CalculatorService"))
                .timeout(Duration.ofSeconds(5)).GET().build(), HttpResponse.BodyHandlers.ofString());
        if (response.statusCode()!=200) throw new IllegalStateException("Service absent de l’annuaire");
        String wsdl = new Gson().fromJson(response.body(), JsonObject.class).get("wsdl_url").getAsString();
        Service service = Service.create(URI.create(wsdl).toURL(), new QName("https://calceo.fr/ws/", "CalculatorService"));
        CalculatorService proxy = service.getPort(CalculatorService.class);
        BindingProvider binding = (BindingProvider) proxy;
        binding.getRequestContext().put("com.sun.xml.ws.connect.timeout", 3000);
        binding.getRequestContext().put("com.sun.xml.ws.request.timeout", 8000);
        CalculationResult result = proxy.calculate(new BigDecimal("8"), new BigDecimal("7"), "multiply");
        if (!"56".equals(result.getValue())) throw new IllegalStateException("Résultat inattendu");
        System.out.println("Proxy Java : " + result.getExpression() + " = " + result.getValue());
    }
}
