package org.example.steps;

import io.cucumber.java.en.And;
import io.cucumber.java.en.Given;
import io.cucumber.java.en.When;
import org.example.config.NBPApi;
import org.example.model.ExchangeValue;

public class CurrencySteps {

    private NBPApi apiClient = new NBPApi();

    @Given("Pobierz kursy walut")
    public void fetchCurrencyRates() throws Exception {
        apiClient.fetchRates();
    }

    @When("Wyswietl kurs dla waluty o kodzie {string}")
    public void displayRateByCode(String code) {
        for (ExchangeValue value : apiClient.getRates()) {
            if (value.getCode().equals(code)) {
                System.out.println("Kod: " + value.getCode());
                System.out.println("Nazwa: " + value.getCurrency());
                System.out.println("Kurs: " + value.getMid());
            }
        }
    }

    @And("Wyswietl kurs dla waluty o nazwie {string}")
    public void displayRateByName(String name) {
        for (ExchangeValue value : apiClient.getRates()) {
            if (value.getCurrency().equals(name)) {
                System.out.println("Kod: " + value.getCode());
                System.out.println("Nazwa: " + value.getCurrency());
                System.out.println("Kurs: " + value.getMid());
            }
        }
    }

    @And("Wyswietl waluty o kursie powyzej {double}")
    public void displayRatesAbove(double threshold) {
        for (ExchangeValue value : apiClient.getRates()) {
            if (value.getMid() > threshold) {
                System.out.println(value.getCurrency() + " " + value.getCode() + " " + value.getMid());
            }
        }
    }

    @And("Wyswietl waluty o kursie ponizej {double}")
    public void displayRatesBelow(double threshold) {
        for (ExchangeValue value : apiClient.getRates()) {
            if (value.getMid() < threshold) {
                System.out.println(value.getCurrency() + " " + value.getCode() + " " + value.getMid());
            }
        }
    }
}