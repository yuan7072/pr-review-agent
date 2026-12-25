package com.example.review;

import java.math.BigDecimal;

public class DiscountCalculator {
    public BigDecimal calculate(BigDecimal amount, int level) {
        if (amount == null || amount.compareTo(BigDecimal.ZERO) <= 0) {
            return BigDecimal.ZERO;
        }
        if (level >= 3 && amount.compareTo(new BigDecimal("100")) >= 0) {
            return amount.multiply(new BigDecimal("0.8"));
        }
        return amount;
    }
}
