package com.houseiq.ws;

import jakarta.xml.ws.Endpoint;

/**
 * ══════════════════════════════════════════════════════════════════
 *  HouseIQ — Point d'entrée du serveur SOAP (mode autonome)
 *
 *  Lance le service SOAP JAX-WS directement sans serveur d'application.
 *  URL du WSDL générée : http://localhost:7000/HousePriceService?wsdl
 *
 *  Lancement :
 *    javac -cp "libs/*" -d out src/main/java/com/houseiq/ws/*.java
 *    java  -cp "libs/*:out" com.houseiq.ws.HousePriceServer
 * ══════════════════════════════════════════════════════════════════
 */
public class HousePriceServer {

    private static final String ENDPOINT_URL =
        "http://0.0.0.0:7000/HousePriceService";

    public static void main(String[] args) throws Exception {

        System.out.println("╔══════════════════════════════════════════════╗");
        System.out.println("║   HouseIQ — Serveur SOAP JAX-WS démarrage   ║");
        System.out.println("╚══════════════════════════════════════════════╝");
        System.out.println();
        System.out.println("  Endpoint SOAP : " + ENDPOINT_URL);
        System.out.println("  WSDL          : " + ENDPOINT_URL + "?wsdl");
        System.out.println("  REST Python   : http://localhost:8000");
        System.out.println();

        // Publier le Web Service via JAX-WS
        HousePriceServiceImpl impl = new HousePriceServiceImpl();
        Endpoint endpoint = Endpoint.publish(ENDPOINT_URL, impl);

        System.out.println("  [OK] Service SOAP publié et en écoute...");
        System.out.println("  Appuyez sur CTRL+C pour arrêter.");
        System.out.println();

        // Enregistrement dans UDDI local (simulé)
        UDDIRegistry.getInstance().register(
            "HousePriceService",
            ENDPOINT_URL + "?wsdl",
            "Service de prédiction du prix des maisons — JAX-WS/SOAP"
        );
        System.out.println("  [UDDI] Service enregistré dans l'annuaire local.");

        // Garder le serveur en vie
        Thread.currentThread().join();
    }
}

