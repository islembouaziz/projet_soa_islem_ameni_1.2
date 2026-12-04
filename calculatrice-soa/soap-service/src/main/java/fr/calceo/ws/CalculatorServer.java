package fr.calceo.ws;

import com.google.gson.Gson;
import com.sun.net.httpserver.Filter;
import com.sun.net.httpserver.HttpContext;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import jakarta.xml.ws.Endpoint;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.Map;
import java.util.Set;

public class CalculatorServer {
    public static final String URL = "http://127.0.0.1:7100/CalculatorService";
    public static String restUrl() { return System.getenv().getOrDefault("CALCEO_REST_URL", "http://127.0.0.1:8100"); }

    private static void register() throws Exception {
        String body = new Gson().toJson(Map.of("name", "CalculatorService", "endpoint", URL,
            "wsdl_url", URL + "?wsdl", "description", "Calculatrice SOAP déléguant le calcul décimal à Python"));
        HttpRequest request = HttpRequest.newBuilder(URI.create(restUrl() + "/registry/CalculatorService"))
            .timeout(Duration.ofSeconds(5)).header("Content-Type", "application/json")
            .PUT(HttpRequest.BodyPublishers.ofString(body)).build();
        HttpResponse<String> response = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build()
            .send(request, HttpResponse.BodyHandlers.ofString());
        if (response.statusCode() != 200) throw new IOException("Annuaire HTTP " + response.statusCode());
    }

    public static void main(String[] args) throws Exception {
        HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", 7100), 0);
        HttpContext context = server.createContext("/CalculatorService");
        Set<String> origins = Set.of("null", "http://localhost:8100", "http://127.0.0.1:8100");
        context.getFilters().add(new Filter() {
            @Override public String description() { return "Local web client CORS"; }
            @Override public void doFilter(HttpExchange exchange, Chain chain) throws IOException {
                String origin = exchange.getRequestHeaders().getFirst("Origin");
                if (origin != null && origins.contains(origin)) {
                    exchange.getResponseHeaders().set("Access-Control-Allow-Origin", origin);
                    exchange.getResponseHeaders().set("Vary", "Origin");
                    exchange.getResponseHeaders().set("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
                    exchange.getResponseHeaders().set("Access-Control-Allow-Headers", "Content-Type, SOAPAction");
                }
                if ("OPTIONS".equals(exchange.getRequestMethod())) {
                    exchange.sendResponseHeaders(204, -1); exchange.close(); return;
                }
                chain.doFilter(exchange);
            }
        });
        Endpoint endpoint = Endpoint.create(new CalculatorServiceImpl(restUrl()));
        endpoint.publish(context);
        server.start();
        Runtime.getRuntime().addShutdownHook(new Thread(() -> { endpoint.stop(); server.stop(0); }));
        try {
            register();
            System.out.println("SOAP prêt : " + URL);
            System.out.println("WSDL : " + URL + "?wsdl");
            System.out.println("Inscrit dans l’annuaire pédagogique HTTP (pas UDDI).");
        } catch (Exception error) {
            endpoint.stop(); server.stop(0);
            System.err.println("Démarrez REST avant SOAP. Inscription impossible : " + error.getMessage());
            System.exit(1);
        }
    }
}
