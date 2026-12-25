package com.example.review;

import java.util.List;

public class OrderService {
    private final OrderRepository repository;

    public OrderService(OrderRepository repository) {
        this.repository = repository;
    }

    public Order cancelOrder(String orderId) {
        Order order = repository.findById(orderId);
        if (order == null) {
            return null;
        }
        if (OrderStatus.CANCELLED.equals(order.getStatus())) {
            return order;
        }
        order.setStatus(OrderStatus.CANCELLED);
        return repository.save(order);
    }

    public List<Order> listByUser(String userId) {
        return repository.findByUser(userId);
    }
}
