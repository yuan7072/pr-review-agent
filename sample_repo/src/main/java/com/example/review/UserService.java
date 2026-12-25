package com.example.review;

import java.io.BufferedReader;
import java.io.FileReader;
import java.io.IOException;

public class UserService {
    public String readConfig() {
        try (BufferedReader reader = new BufferedReader(new FileReader("config.properties"))) {
            return reader.readLine();
        } catch (IOException e) {
            throw new IllegalStateException("read config failed", e);
        }
    }

    public void notifyUser(String phone) {
        System.out.println("notify " + mask(phone));
    }

    private String mask(String phone) {
        if (phone == null || phone.length() < 7) {
            return "****";
        }
        return phone.substring(0, 3) + "****" + phone.substring(phone.length() - 4);
    }
}
