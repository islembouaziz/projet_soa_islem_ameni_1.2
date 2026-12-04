package com.houseiq.ws;

import java.util.HashMap;
import java.util.Map;
import java.util.Collections;

/**
 * ══════════════════════════════════════════════════════════════════
 *  HouseIQ — Annuaire UDDI Local (Simulé)
 *
 *  Dans un vrai système SOA, UDDI (Universal Description, Discovery
 *  and Integration) est un registre central externe (ex: Apache jUDDI).
 *
 *  Ce registre local simule exactement le comportement de UDDI :
 *   1. register()   → Publication du service (Publish)
 *   2. lookup()     → Découverte du WSDL par le client (Find)
 *   3. getAll()     → Liste de tous les services disponibles
 *
 *  Cycle SOA complet :
 *    Client → lookup(UDDI) → reçoit WSDL URL → appelle SOAP Service
 * ══════════════════════════════════════════════════════════════════
 */
public class UDDIRegistry {

    // Singleton
    private static final UDDIRegistry INSTANCE = new UDDIRegistry();

    public static UDDIRegistry getInstance() { return INSTANCE; }

    private UDDIRegistry() {}

    // Annuaire : nom → {wsdlUrl, description}
    private final Map<String, ServiceEntry> registry = new HashMap<>();

    /**
     * Enregistre un Web Service dans l'annuaire UDDI.
     * Appelé par le serveur au démarrage (Publish phase).
     */
    public void register(String serviceName, String wsdlUrl, String description) {
        registry.put(serviceName, new ServiceEntry(wsdlUrl, description));
        System.out.println("[UDDI] Enregistrement : " + serviceName + " → " + wsdlUrl);
    }

    /**
     * Recherche un service dans l'annuaire UDDI par son nom.
     * Retourne l'URL du WSDL pour que le client puisse générer son Proxy.
     * (Find/Bind phase)
     *
     * @param serviceName Nom du service à trouver
     * @return URL du WSDL, ou null si introuvable
     */
    public String lookup(String serviceName) {
        ServiceEntry entry = registry.get(serviceName);
        if (entry != null) {
            System.out.println("[UDDI] Lookup de '" + serviceName + "' → " + entry.wsdlUrl);
            return entry.wsdlUrl;
        }
        System.out.println("[UDDI] Service '" + serviceName + "' introuvable dans l'annuaire !");
        return null;
    }

    /**
     * Retourne tous les services enregistrés.
     */
    public Map<String, ServiceEntry> getAll() {
        return Collections.unmodifiableMap(registry);
    }

    /**
     * DTO interne représentant une entrée dans l'annuaire UDDI.
     */
    public static class ServiceEntry {
        public final String wsdlUrl;
        public final String description;

        public ServiceEntry(String wsdlUrl, String description) {
            this.wsdlUrl     = wsdlUrl;
            this.description = description;
        }

        @Override
        public String toString() {
            return "ServiceEntry{wsdlUrl='" + wsdlUrl + "', description='" + description + "'}";
        }
    }
}

