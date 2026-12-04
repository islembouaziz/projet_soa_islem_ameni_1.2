package fr.calceo.ws;

import jakarta.xml.ws.WebFault;

@WebFault(name = "CalculationFault", targetNamespace = "https://calceo.fr/ws/")
public class CalculationFault extends Exception {
    private final FaultDetail faultInfo;
    public CalculationFault(String message, FaultDetail detail) { super(message); this.faultInfo = detail; }
    public CalculationFault(String code, String message) { this(message, new FaultDetail(code, message)); }
    public FaultDetail getFaultInfo() { return faultInfo; }
}
