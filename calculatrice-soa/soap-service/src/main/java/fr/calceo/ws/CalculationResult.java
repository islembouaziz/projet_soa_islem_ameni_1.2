package fr.calceo.ws;

public class CalculationResult {
    private String value;
    private String expression;
    private String operation;
    private boolean rounded;
    public CalculationResult() {}
    public String getValue() { return value; }
    public void setValue(String value) { this.value = value; }
    public String getExpression() { return expression; }
    public void setExpression(String expression) { this.expression = expression; }
    public String getOperation() { return operation; }
    public void setOperation(String operation) { this.operation = operation; }
    public boolean isRounded() { return rounded; }
    public void setRounded(boolean rounded) { this.rounded = rounded; }
}
