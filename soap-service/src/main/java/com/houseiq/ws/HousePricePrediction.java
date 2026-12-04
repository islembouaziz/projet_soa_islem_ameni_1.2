package com.houseiq.ws;

/**
 * Data Transfer Object (DTO) — transfert des données maison.
 * Utilisé comme paramètre SOAP entre le client et le service JAX-WS.
 */
public class HousePricePrediction {

    // Paramètres numériques
    private int overallQual    = 5;
    private int grLivArea      = 1500;
    private int totalBsmtSF    = 800;
    private int yearBuilt      = 2000;
    private int yrSold         = 2010;
    private int garageCars     = 2;
    private int fullBath       = 2;
    private int halfBath       = 0;
    private int bsmtFullBath   = 0;
    private int bsmtHalfBath   = 0;
    private int totRmsAbvGrd   = 7;
    private int fireplaces     = 1;
    private int lotArea        = 8500;
    private int garageArea     = 480;
    private int openPorchSF    = 40;
    private int woodDeckSF     = 0;

    // Paramètres catégoriels
    private String neighborhood    = "NAmes";
    private String msZoning        = "RL";
    private String houseStyle      = "1Story";
    private String exterQual       = "TA";
    private String kitchenQual     = "TA";
    private String bsmtQual        = "TA";
    private String foundation      = "PConc";
    private String centralAir      = "Y";
    private String saleType        = "WD";
    private String saleCondition   = "Normal";

    // ---- Getters & Setters ----

    public int getOverallQual()    { return overallQual; }
    public void setOverallQual(int v) { this.overallQual = v; }

    public int getGrLivArea()      { return grLivArea; }
    public void setGrLivArea(int v) { this.grLivArea = v; }

    public int getTotalBsmtSF()    { return totalBsmtSF; }
    public void setTotalBsmtSF(int v) { this.totalBsmtSF = v; }

    public int getYearBuilt()      { return yearBuilt; }
    public void setYearBuilt(int v) { this.yearBuilt = v; }

    public int getYrSold()         { return yrSold; }
    public void setYrSold(int v)   { this.yrSold = v; }

    public int getGarageCars()     { return garageCars; }
    public void setGarageCars(int v) { this.garageCars = v; }

    public int getFullBath()       { return fullBath; }
    public void setFullBath(int v) { this.fullBath = v; }

    public int getHalfBath()       { return halfBath; }
    public void setHalfBath(int v) { this.halfBath = v; }

    public int getBsmtFullBath()   { return bsmtFullBath; }
    public void setBsmtFullBath(int v) { this.bsmtFullBath = v; }

    public int getBsmtHalfBath()   { return bsmtHalfBath; }
    public void setBsmtHalfBath(int v) { this.bsmtHalfBath = v; }

    public int getTotRmsAbvGrd()   { return totRmsAbvGrd; }
    public void setTotRmsAbvGrd(int v) { this.totRmsAbvGrd = v; }

    public int getFireplaces()     { return fireplaces; }
    public void setFireplaces(int v) { this.fireplaces = v; }

    public int getLotArea()        { return lotArea; }
    public void setLotArea(int v)  { this.lotArea = v; }

    public int getGarageArea()     { return garageArea; }
    public void setGarageArea(int v) { this.garageArea = v; }

    public int getOpenPorchSF()    { return openPorchSF; }
    public void setOpenPorchSF(int v) { this.openPorchSF = v; }

    public int getWoodDeckSF()     { return woodDeckSF; }
    public void setWoodDeckSF(int v) { this.woodDeckSF = v; }

    public String getNeighborhood()  { return neighborhood; }
    public void setNeighborhood(String v) { this.neighborhood = v; }

    public String getMsZoning()      { return msZoning; }
    public void setMsZoning(String v) { this.msZoning = v; }

    public String getHouseStyle()    { return houseStyle; }
    public void setHouseStyle(String v) { this.houseStyle = v; }

    public String getExterQual()     { return exterQual; }
    public void setExterQual(String v) { this.exterQual = v; }

    public String getKitchenQual()   { return kitchenQual; }
    public void setKitchenQual(String v) { this.kitchenQual = v; }

    public String getBsmtQual()      { return bsmtQual; }
    public void setBsmtQual(String v) { this.bsmtQual = v; }

    public String getFoundation()    { return foundation; }
    public void setFoundation(String v) { this.foundation = v; }

    public String getCentralAir()    { return centralAir; }
    public void setCentralAir(String v) { this.centralAir = v; }

    public String getSaleType()      { return saleType; }
    public void setSaleType(String v) { this.saleType = v; }

    public String getSaleCondition() { return saleCondition; }
    public void setSaleCondition(String v) { this.saleCondition = v; }
}

