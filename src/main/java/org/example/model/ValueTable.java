package org.example.model;

import java.util.List;

public class ValueTable {
    private String table;
    private String no;
    private String effectiveDate;
    private List<ExchangeValue> rates;

    public String getTable() {
        return table;
    }

    public String getNo() {
        return no;
    }

    public String getEffectiveDate() {
        return effectiveDate;
    }

    public List<ExchangeValue> getRates() {
        return rates;
    }
}