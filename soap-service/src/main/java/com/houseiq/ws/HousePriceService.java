package com.houseiq.ws;

import jakarta.jws.WebMethod;
import jakarta.jws.WebParam;
import jakarta.jws.WebResult;
import jakarta.jws.WebService;
import jakarta.xml.ws.BindingType;
import jakarta.xml.ws.soap.SOAPBinding;

/**
 * ══════════════════════════════════════════════════════════════════
 *  HouseIQ — Service SOAP (JAX-WS / Jakarta EE)
 *  Interface du Web Service exposé côté serveur Java.
 *
 *  Le Skeleton JAX-WS désérialise le message SOAP entrant,
 *  appelle ces méthodes, et re-sérialise la réponse en SOAP/XML.
 *
 *  Architecture : Client → UDDI → [ce service] → REST Python → ML
 * ══════════════════════════════════════════════════════════════════
 */
@WebService(
    name            = "HousePriceService",
    targetNamespace = "http://ws.houseiq.com/"
)
@BindingType(SOAPBinding.SOAP11HTTP_BINDING)
public interface HousePriceService {

    /**
     * Prédit le prix d'une maison à partir de ses caractéristiques.
     * Le service délègue au service REST Python via HTTP interne.
     *
     * @param features DTO contenant les caractéristiques de la maison
     * @return Prix prédit en USD (arrondi à 2 décimales)
     */
    @WebMethod(operationName = "predictPrice")
    @WebResult(name = "predictedPrice")
    double predictPrice(
        @WebParam(name = "houseFeatures") HousePricePrediction features
    );

    /**
     * Retourne le statut du service et de ses dépendances.
     */
    @WebMethod(operationName = "getStatus")
    @WebResult(name = "statusReport")
    String getStatus();

    /**
     * Retourne les statistiques globales du dataset d'entraînement.
     */
    @WebMethod(operationName = "getDatasetStats")
    @WebResult(name = "statsJson")
    String getDatasetStats();
}

