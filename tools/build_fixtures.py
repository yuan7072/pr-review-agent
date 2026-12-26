"""Build the sample Java repository and 15 review fixtures.

Run from the project root:
    .venv\\Scripts\\python.exe tools\\build_fixtures.py
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = ROOT / "sample_repo"
SRC = REPO / "src" / "main" / "java" / "com" / "example" / "review"
FIXTURES = ROOT / "fixtures"

base_files = {
    "OrderStatus.java": """package com.example.review;

public enum OrderStatus {
    CREATED,
    PAID,
    CANCELLED
}
""",
    "Order.java": """package com.example.review;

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
""",
    "OrderRepository.java": """package com.example.review;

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
""",
    "JdbcOrderRepository.java": """package com.example.review;

public class JdbcOrderRepository {
    public String buildUserOrdersSql(String userId) {
        return "select id, user_id, amount, status from orders where user_id = ?";
    }
}
""",
    "OrderService.java": """package com.example.review;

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
""",
    "PaymentService.java": """package com.example.review;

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
""",
    "UserService.java": """package com.example.review;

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
""",
    "DiscountCalculator.java": """package com.example.review;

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
""",
    "DateUtils.java": """package com.example.review;

import java.time.LocalDate;
import java.time.format.DateTimeFormatter;

public class DateUtils {
    private static final DateTimeFormatter FORMATTER = DateTimeFormatter.ofPattern("yyyy-MM-dd");

    public static String format(LocalDate date) {
        return FORMATTER.format(date);
    }
}
""",
}

# Each case: id, kind (bug/clean), title, file, old snippet, new snippet.
cases = [
    {
        "id": "bug_01_null_cancel",
        "kind": "bug",
        "title": "cancelOrder 缺少 null 检查",
        "file": "OrderService.java",
        "old": """        Order order = repository.findById(orderId);
        if (order == null) {
            return null;
        }
        if (OrderStatus.CANCELLED.equals(order.getStatus())) {""",
        "new": """        Order order = repository.findById(orderId);
        if (OrderStatus.CANCELLED.equals(order.getStatus())) {""",
        "expected": "空指针风险：order 可能为 null",
    },
    {
        "id": "bug_02_n_plus_one",
        "kind": "bug",
        "title": "listByUser 产生 N+1 查询",
        "file": "OrderService.java",
        "old": """    public List<Order> listByUser(String userId) {
        return repository.findByUser(userId);
    }""",
        "new": """    public List<Order> listByUser(String userId) {
        List<Order> orders = repository.findByUser(userId);
        for (Order order : orders) {
            repository.findById(order.getId());
        }
        return orders;
    }""",
        "expected": "性能：逐条重复查询（N+1）",
    },
    {
        "id": "bug_03_swallow_exception",
        "kind": "bug",
        "title": "refund 吞掉异常",
        "file": "PaymentService.java",
        "old": """        try {
            processRefund(order);
        } catch (Exception e) {
            throw new IllegalStateException("refund failed", e);
        }""",
        "new": """        try {
            processRefund(order);
        } catch (Exception e) {
            // ignore
        }""",
        "expected": "异常被静默吞掉，失败不可观测",
    },
    {
        "id": "bug_04_hardcoded_key",
        "kind": "bug",
        "title": "支付密钥硬编码",
        "file": "PaymentService.java",
        "old": """    private final String apiKey = System.getenv("PAYMENT_API_KEY");""",
        "new": """    private final String apiKey = "sk_live_123456789";""",
        "expected": "安全：密钥硬编码",
    },
    {
        "id": "bug_05_resource_leak",
        "kind": "bug",
        "title": "readConfig 未关闭资源",
        "file": "UserService.java",
        "old": """        try (BufferedReader reader = new BufferedReader(new FileReader("config.properties"))) {
            return reader.readLine();
        } catch (IOException e) {""",
        "new": """        try {
            BufferedReader reader = new BufferedReader(new FileReader("config.properties"));
            return reader.readLine();
        } catch (IOException e) {""",
        "expected": "资源未关闭，可能泄漏",
    },
    {
        "id": "bug_06_log_pii",
        "kind": "bug",
        "title": "日志泄露手机号",
        "file": "UserService.java",
        "old": """        System.out.println("notify " + mask(phone));""",
        "new": """        System.out.println("notify " + phone);""",
        "expected": "日志中输出完整手机号（PII）",
    },
    {
        "id": "bug_07_sql_injection",
        "kind": "bug",
        "title": "SQL 字符串拼接",
        "file": "JdbcOrderRepository.java",
        "old": """        return "select id, user_id, amount, status from orders where user_id = ?";""",
        "new": """        return "select id, user_id, amount, status from orders where user_id = '" + userId + "'";""",
        "expected": "SQL 注入：用户输入拼接到 SQL",
    },
    {
        "id": "bug_08_boundary",
        "kind": "bug",
        "title": "满减边界条件错误",
        "file": "DiscountCalculator.java",
        "old": """        if (level >= 3 && amount.compareTo(new BigDecimal("100")) >= 0) {""",
        "new": """        if (level >= 3 && amount.compareTo(new BigDecimal("100")) > 0) {""",
        "expected": "金额正好 100 时没有打折，边界错误",
    },
    {
        "id": "bug_09_thread_unsafe_formatter",
        "kind": "bug",
        "title": "静态 SimpleDateFormat 线程不安全",
        "file": "DateUtils.java",
        "old": """    private static final DateTimeFormatter FORMATTER = DateTimeFormatter.ofPattern("yyyy-MM-dd");

    public static String format(LocalDate date) {
        return FORMATTER.format(date);
    }""",
        "new": """    private static final java.text.SimpleDateFormat FORMATTER =
            new java.text.SimpleDateFormat("yyyy-MM-dd");

    public static String format(LocalDate date) {
        return FORMATTER.format(java.sql.Date.valueOf(date));
    }""",
        "expected": "并发：共享 SimpleDateFormat 线程不安全",
    },
    {
        "id": "bug_10_null_status",
        "kind": "bug",
        "title": "状态比较顺序导致 NPE",
        "file": "OrderService.java",
        "old": """        if (OrderStatus.CANCELLED.equals(order.getStatus())) {""",
        "new": """        if (order.getStatus().equals(OrderStatus.CANCELLED)) {""",
        "expected": "order.getStatus() 可能为 null，常量应放在前面",
    },
    {
        "id": "clean_01_require_non_null",
        "kind": "clean",
        "title": "构造器补充 requireNonNull",
        "file": "OrderService.java",
        "old": """    public OrderService(OrderRepository repository) {
        this.repository = repository;
    }""",
        "new": """    public OrderService(OrderRepository repository) {
        this.repository = java.util.Objects.requireNonNull(repository, "repository");
    }""",
        "expected": "无明确问题",
    },
    {
        "id": "clean_02_use_signum",
        "kind": "clean",
        "title": "用 signum 简化金额判断",
        "file": "DiscountCalculator.java",
        "old": """        if (amount == null || amount.compareTo(BigDecimal.ZERO) <= 0) {""",
        "new": """        if (amount == null || amount.signum() <= 0) {""",
        "expected": "无明确问题",
    },
    {
        "id": "clean_03_refund_guard",
        "kind": "clean",
        "title": "refund 显式参数校验",
        "file": "PaymentService.java",
        "old": """    public void refund(Order order) {
        try {
            processRefund(order);""",
        "new": """    public void refund(Order order) {
        if (order == null) {
            throw new IllegalArgumentException("order is null");
        }
        try {
            processRefund(order);""",
        "expected": "无明确问题",
    },
    {
        "id": "clean_04_nio_reader",
        "kind": "clean",
        "title": "使用 NIO 读取配置",
        "file": "UserService.java",
        "old": """        try (BufferedReader reader = new BufferedReader(new FileReader("config.properties"))) {""",
        "new": """        try (BufferedReader reader = java.nio.file.Files.newBufferedReader(
                java.nio.file.Path.of("config.properties"))) {""",
        "expected": "无明确问题",
    },
    {
        "id": "clean_05_iso_formatter",
        "kind": "clean",
        "title": "使用 ISO 日期格式器",
        "file": "DateUtils.java",
        "old": """    private static final DateTimeFormatter FORMATTER = DateTimeFormatter.ofPattern("yyyy-MM-dd");""",
        "new": """    private static final DateTimeFormatter FORMATTER = DateTimeFormatter.ISO_LOCAL_DATE;""",
        "expected": "无明确问题",
    },
    {
        "id": "clean_06_require_order_id",
        "kind": "clean",
        "title": "cancelOrder 校验 orderId",
        "file": "OrderService.java",
        "old": """    public Order cancelOrder(String orderId) {
        Order order = repository.findById(orderId);""",
        "new": """    public Order cancelOrder(String orderId) {
        java.util.Objects.requireNonNull(orderId, "orderId");
        Order order = repository.findById(orderId);""",
        "expected": "无明确问题",
    },
    {
        "id": "clean_07_sql_constant",
        "kind": "clean",
        "title": "提取 SQL 常量",
        "file": "JdbcOrderRepository.java",
        "old": """public class JdbcOrderRepository {
    public String buildUserOrdersSql(String userId) {
        return "select id, user_id, amount, status from orders where user_id = ?";
    }
}""",
        "new": """public class JdbcOrderRepository {
    private static final String USER_ORDERS_SQL =
            "select id, user_id, amount, status from orders where user_id = ?";

    public String buildUserOrdersSql(String userId) {
        return USER_ORDERS_SQL;
    }
}""",
        "expected": "无明确问题",
    },
    {
        "id": "clean_08_notify_null_guard",
        "kind": "clean",
        "title": "notifyUser 判空",
        "file": "UserService.java",
        "old": """    public void notifyUser(String phone) {
        System.out.println("notify " + mask(phone));
    }""",
        "new": """    public void notifyUser(String phone) {
        if (phone == null) {
            return;
        }
        System.out.println("notify " + mask(phone));
    }""",
        "expected": "无明确问题",
    },
    {
        "id": "clean_09_order_require_fields",
        "kind": "clean",
        "title": "Order 构造器校验字段",
        "file": "Order.java",
        "old": """    public Order(String id, String userId, BigDecimal amount, String contactPhone) {
        this.id = id;
        this.userId = userId;
        this.amount = amount;
        this.contactPhone = contactPhone;
    }""",
        "new": """    public Order(String id, String userId, BigDecimal amount, String contactPhone) {
        this.id = java.util.Objects.requireNonNull(id, "id");
        this.userId = java.util.Objects.requireNonNull(userId, "userId");
        this.amount = java.util.Objects.requireNonNull(amount, "amount");
        this.contactPhone = contactPhone;
    }""",
        "expected": "无明确问题",
    },
    {
        "id": "clean_10_date_null_guard",
        "kind": "clean",
        "title": "日期格式化前判空",
        "file": "DateUtils.java",
        "old": """    public static String format(LocalDate date) {
        return FORMATTER.format(date);
    }""",
        "new": """    public static String format(LocalDate date) {
        if (date == null) {
            return "";
        }
        return FORMATTER.format(date);
    }""",
        "expected": "无明确问题",
    },
]

RULE_BY_ID = {
    "bug_01_null_cancel": "R01",
    "bug_02_n_plus_one": "R07",
    "bug_03_swallow_exception": "R02",
    "bug_04_hardcoded_key": "R05",
    "bug_05_resource_leak": "R03",
    "bug_06_log_pii": "R06",
    "bug_07_sql_injection": "R04",
    "bug_08_boundary": "R08",
    "bug_09_thread_unsafe_formatter": "R09",
    "bug_10_null_status": "R10",
}


def run(cmd: list[str], cwd: Path = REPO) -> str:
    result = subprocess.run(cmd, cwd=str(cwd), text=True, capture_output=True)
    if result.returncode != 0:
        raise RuntimeError(f"command failed: {cmd}\n{result.stdout}\n{result.stderr}")
    return result.stdout.strip()


def main() -> None:
    SRC.mkdir(parents=True, exist_ok=True)
    FIXTURES.mkdir(parents=True, exist_ok=True)
    for name, content in base_files.items():
        (SRC / name).write_text(content, encoding="utf-8")

    # initialize git base
    if not (REPO / ".git").exists():
        run(["git", "init"])
    run(["git", "config", "user.name", "Review Demo"])
    run(["git", "config", "user.email", "demo@example.com"])
    run(["git", "add", "."])
    run(["git", "commit", "-m", "base sample repo"])

    manifest = []
    for case in cases:
        path = SRC / case["file"]
        original = path.read_text(encoding="utf-8")
        if case["old"] not in original:
            raise RuntimeError(f"old snippet not found for {case['id']}")
        path.write_text(original.replace(case["old"], case["new"], 1), encoding="utf-8")
        patch = run(["git", "diff", "--no-color", "--unified=3"])
        if not patch:
            raise RuntimeError(f"empty diff for {case['id']}")
        (FIXTURES / f"{case['id']}.patch").write_text(patch + "\n", encoding="utf-8")
        manifest.append({
            "id": case["id"],
            "kind": case["kind"],
            "title": case["title"],
            "file": case["file"],
            "expected": case["expected"],
            "expected_rule": RULE_BY_ID.get(case["id"]),
        })
        run(["git", "checkout", "--", "."])

    (FIXTURES / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    # Keep the fixture repo as plain files under the main project repo.
    shutil.rmtree(REPO / ".git", ignore_errors=True)
    print(f"created {len(cases)} fixtures under {FIXTURES}")


if __name__ == "__main__":
    main()
