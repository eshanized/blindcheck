package com.example;

import java.math.BigDecimal;

public class Ledger {
    // Deliberate Layer 1 fixture: BigDecimal constructed from double introduces binary float noise.
    public static BigDecimal addFee(double amount) {
        return new BigDecimal(amount).add(new BigDecimal("0.01"));
    }

    // Deliberate Layer 1 fixture: silent int overflow in balance addition.
    public static int addBalance(int balance, int delta) {
        return balance + delta;
    }
}
