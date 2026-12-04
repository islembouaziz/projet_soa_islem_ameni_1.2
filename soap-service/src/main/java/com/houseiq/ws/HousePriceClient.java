package com.houseiq.ws;

import jakarta.xml.ws.Service;
import javax.xml.namespace.QName;
import java.net.URL;
import java.util.Scanner;

/**
 * ══════════════════════════════════════════════════════════════════
 *  HouseIQ — Client SOAP Java (simule le cycle complet SOA)
 *
 *  Cycle complet SOA :
 *   1. Consulte l'annuaire UDDI local → obtient l'URL du WSDL
 *   2. Charge dynamiquement le WSDL → crée le Proxy JAX-WS
 *   3. Appelle predictPrice() via SOAP → reçoit le prix prédit
 *
 *  Lancement :
 *    java -cp "libs/*:out" com.houseiq.ws.HousePriceClient
 * ══════════════════════════════════════════════════════════════════
 */
public class HousePriceClient {

    public static void main(String[] args) throws Exception {

        System.out.println("╔══════════════════════════════════════════════╗");
        System.out.println("║   HouseIQ — Client SOAP — Cycle SOA Complet  ║");
        System.out.println("╚══════════════════════════════════════════════╝");
        System.out.println();

        // ── ÉTAPE 1 : Consulter l'annuaire UDDI ──────────────────
        System.out.println("ÉTAPE 1 ▶ Consultation de l'annuaire UDDI...");
        UDDIRegistry uddi = UDDIRegistry.getInstance();

        // Simuler l'enregistrement (normalement fait par le serveur)
        uddi.register(
            "HousePriceService",
            "http://localhost:7000/HousePriceService?wsdl",
            "Service de prédiction du prix des maisons"
        );

        String wsdlUrl = uddi.lookup("HousePriceService");
        if (wsdlUrl == null) {
            System.err.println("[ERREUR] Service introuvable dans UDDI !");
            return;
        }
        System.out.println("  [UDDI] ✓ WSDL obtenu : " + wsdlUrl);
        System.out.println();

        // ── ÉTAPE 2 : Charger le WSDL et créer le Proxy JAX-WS ──
        System.out.println("ÉTAPE 2 ▶ Chargement du WSDL et création du Proxy...");
        URL wsdl = new URL(wsdlUrl);
        QName serviceName = new QName("http://ws.houseiq.com/", "HousePriceService");

        // JAX-WS génère automatiquement le Proxy (Stub) depuis le WSDL
        Service service = Service.create(wsdl, serviceName);
        HousePriceService proxy = service.getPort(HousePriceService.class);
        System.out.println("  [JAX-WS] ✓ Proxy généré avec succès");
        System.out.println();

        // ── ÉTAPE 3 : Vérifier le statut du service ──────────────
        System.out.println("ÉTAPE 3 ▶ Vérification du statut du service...");
        String status = proxy.getStatus();
        System.out.println("  [STATUS] " + status);
        System.out.println();

        // ── ÉTAPE 4 : Préparer et envoyer la requête SOAP ────────
        System.out.println("ÉTAPE 4 ▶ Envoi de la requête SOAP predictPrice()...");

        // Maison de test #1 — Maison standard
        HousePricePrediction house1 = new HousePricePrediction();
        house1.setOverallQual(7);
        house1.setGrLivArea(1800);
        house1.setTotalBsmtSF(900);
        house1.setYearBuilt(2005);
        house1.setYrSold(2010);
        house1.setGarageCars(2);
        house1.setFullBath(2);
        house1.setNeighborhood("CollgCr");
        house1.setExterQual("Gd");
        house1.setKitchenQual("Gd");

        System.out.println("  Maison #1 : OverallQual=7, Surface=1800 sqft, Année=2005");
        double price1 = proxy.predictPrice(house1);
        System.out.printf("  [RÉSULTAT] ✓ Prix prédit : $%,.2f%n", price1);
        System.out.println();

        // Maison de test #2 — Maison de luxe
        System.out.println("ÉTAPE 5 ▶ Test avec maison de luxe...");
        HousePricePrediction house2 = new HousePricePrediction();
        house2.setOverallQual(10);
        house2.setGrLivArea(3500);
        house2.setTotalBsmtSF(1800);
        house2.setYearBuilt(2015);
        house2.setYrSold(2020);
        house2.setGarageCars(3);
        house2.setFullBath(4);
        house2.setNeighborhood("NridgHt");
        house2.setExterQual("Ex");
        house2.setKitchenQual("Ex");
        house2.setFoundation("PConc");

        System.out.println("  Maison #2 : OverallQual=10, Surface=3500 sqft, Année=2015 (LUXE)");
        double price2 = proxy.predictPrice(house2);
        System.out.printf("  [RÉSULTAT] ✓ Prix prédit : $%,.2f%n", price2);
        System.out.println();

        // Maison de test #3 — Petit budget
        System.out.println("ÉTAPE 6 ▶ Test avec petite maison...");
        HousePricePrediction house3 = new HousePricePrediction();
        house3.setOverallQual(4);
        house3.setGrLivArea(900);
        house3.setTotalBsmtSF(400);
        house3.setYearBuilt(1975);
        house3.setYrSold(2008);
        house3.setGarageCars(1);
        house3.setFullBath(1);
        house3.setNeighborhood("BrkSide");

        System.out.println("  Maison #3 : OverallQual=4, Surface=900 sqft, Année=1975 (BUDGET)");
        double price3 = proxy.predictPrice(house3);
        System.out.printf("  [RÉSULTAT] ✓ Prix prédit : $%,.2f%n", price3);
        System.out.println();

        // ── RÉSUMÉ ────────────────────────────────────────────────
        System.out.println("══════════════════════════════════════════════");
        System.out.println("  RÉSUMÉ DES PRÉDICTIONS SOAP");
        System.out.println("══════════════════════════════════════════════");
        System.out.printf("  Maison Standard (7/10, 1800 sqft) : $%,.2f%n", price1);
        System.out.printf("  Maison Luxe     (10/10, 3500 sqft) : $%,.2f%n", price2);
        System.out.printf("  Petit Budget    (4/10,  900 sqft)  : $%,.2f%n", price3);
        System.out.println("══════════════════════════════════════════════");

        // Stats dataset
        System.out.println("\nSTATISTIQUES DU DATASET :");
        System.out.println(proxy.getDatasetStats());
    }
}

