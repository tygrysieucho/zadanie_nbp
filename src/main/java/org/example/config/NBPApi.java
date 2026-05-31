package org.example.config;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import io.restassured.RestAssured;
import io.restassured.response.Response;
import org.example.model.ExchangeValue;
import org.example.model.ValueTable;

import java.util.Collections;
import java.util.List;

public class NBPApi {

    private static final String BASE_URL = "http://api.nbp.pl";
    private static final String ENDPOINT = "/api/exchangerates/tables/A";

    private List<ExchangeValue> values = Collections.emptyList();
    private int statusCode;

    public void fetchRates() throws Exception {
        RestAssured.baseURI = BASE_URL;

        Response response = RestAssured
                .given()
                .accept("application/json")
                .get(ENDPOINT);

        statusCode = response.getStatusCode();
        System.out.println("HTTP Status Code: " + statusCode);


        ObjectMapper mapper = new ObjectMapper();
        List<ValueTable> tables = mapper.readValue(
                response.asString(),
                new TypeReference<List<ValueTable>>() {
                }
        );
        values = tables.get(0).getRates();
    }

    public List<ExchangeValue> getRates() {
        return values;
    }
}