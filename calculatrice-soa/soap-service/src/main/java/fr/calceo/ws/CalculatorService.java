package fr.calceo.ws;

import jakarta.jws.WebMethod;
import jakarta.jws.WebParam;
import jakarta.jws.WebResult;
import jakarta.jws.WebService;
import java.math.BigDecimal;

@WebService(name = "CalculatorService", targetNamespace = "https://calceo.fr/ws/")
public interface CalculatorService {
    @WebMethod @WebResult(name = "calculation")
    CalculationResult calculate(@WebParam(name = "a") BigDecimal a,
                                @WebParam(name = "b") BigDecimal b,
                                @WebParam(name = "operation") String operation) throws CalculationFault;
    @WebMethod @WebResult(name = "status")
    String getStatus() throws CalculationFault;
}
