package com.example.review;

import java.math.BigDecimal;

public class Order {
    private final String id;
    private final String userId;
    private final BigDecimal amount;
    private final String contactPhone;
    private OrderStatus status = OrderStatus.CREATED;

    public Order(String id, String userId, BigDecimal amount, String contactPhone) {
        this.id = id;
        this.userId = userId;
        this.amount = amount;
        this.contactPhone = contactPhone;
    }

    public String getId() {
        return id;
    }

    public String getUserId() {
        return userId;
    }

    public BigDecimal getAmount() {
        return amount;
    }

    public String getContactPhone() {
        return contactPhone;
    }

    public OrderStatus getStatus() {
        return status;
    }

    public void setStatus(OrderStatus status) {
        this.status = status;
    }
}
