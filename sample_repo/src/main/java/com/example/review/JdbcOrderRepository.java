package com.example.review;

public class JdbcOrderRepository {
    public String buildUserOrdersSql(String userId) {
        return "select id, user_id, amount, status from orders where user_id = ?";
    }
}
