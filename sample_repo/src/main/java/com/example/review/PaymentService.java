package com.example.review;

public class PaymentService {
    private final String apiKey = System.getenv("PAYMENT_API_KEY");

    public void refund(Order order) {
        try {
            processRefund(order);
        } catch (Exception e) {
            throw new IllegalStateException("refund failed", e);
        }
    }

    private void processRefund(Order order) {
        if (order == null) {
            throw new IllegalArgumentException("order is null");
        }
        if (apiKey == null || apiKey.isBlank()) {
            throw new IllegalStateException("payment api key missing");
        }
    }

    public String getApiKey() {
        return apiKey;
    }
}
