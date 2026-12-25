package com.example.review;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class OrderRepository {
    private final Map<String, Order> store = new HashMap<>();

    public Order findById(String id) {
        return store.get(id);
    }

    public List<Order> findByUser(String userId) {
        List<Order> result = new ArrayList<>();
        for (Order order : store.values()) {
            if (order.getUserId().equals(userId)) {
                result.add(order);
            }
        }
        return result;
    }

    public Order save(Order order) {
        store.put(order.getId(), order);
        return order;
    }
}
