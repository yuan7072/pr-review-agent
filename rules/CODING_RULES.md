# Java 代码评审规范（示例）

> 用途：本项目的团队规范语料，后续由 BM25 检索并引用到评审意见里。  
> 这是示例规范，不是某家公司的真实制度；后续可按需修改。

## R01 空指针与参数校验（严重级别：high，类别：bug）

访问对象字段/方法前，必须确认对象可能为空；外部传入的 ID、参数要做非空校验。  
推荐：`Objects.requireNonNull(orderId, "orderId")`；常量比较写成 `"CANCELLED".equals(status)` 或 `OrderStatus.CANCELLED.equals(status)`，避免 `status.equals(...)` 触发 NPE。

## R02 异常处理（严重级别：high，类别：bug）

不得空 `catch` 吞掉异常，也不得只打印日志后继续正常返回。  
捕获后应：包装为业务异常向上抛、记录上下文并告警，或按明确策略降级；不要静默失败。

## R03 资源关闭（严重级别：high，类别：bug）

`FileInputStream`、`BufferedReader`、数据库连接/Statement/ResultSet 等必须关闭。  
优先使用 try-with-resources；不要依赖 GC 或手动 close 而遗漏异常路径。

## R04 SQL 注入（严重级别：high，类别：security）

关键词：SQL 注入、SQL injection、SQL 字符串拼接、Jdbc、user_id、userId、PreparedStatement、占位符、拼接用户输入。

禁止把用户输入拼进 SQL 字符串。  
必须使用 `PreparedStatement` 参数占位符（`?`）或等价的安全查询构造器；动态表名/列名要走白名单。

## R05 密钥与敏感配置（严重级别：high，类别：security）

禁止在源码/测试/日志中硬编码 API Key、数据库密码、Token。  
应从环境变量、密钥管理服务或受保护的配置读取；示例配置使用占位符。

## R06 日志隐私（严重级别：high，类别：security）

日志、异常消息中不得输出完整手机号、身份证号、银行卡号、地址、Token 等个人敏感信息。  
需要排查时使用脱敏形式（如 `138****1234`）或只记录 hash/ID。

## R07 循环内查库（严重级别：medium，类别：performance）

避免在循环里逐条调用 `findById`/RPC，形成 N+1。  
优先批量查询（`in`、批量接口）或一次查询后在内存映射；注意 `in` 参数数量上限。

## R08 金额与边界条件（严重级别：high，类别：bug）

金额计算要明确边界：0 元、恰好等于阈值、负数、null、空集合。  
使用 `BigDecimal`，不要用 `double`/`float` 做金额；比较用 `compareTo`，不要用 `equals`；明确 `>=` 与 `>` 的业务差别。

## R09 日期与线程安全（严重级别：medium，类别：concurrency）

`SimpleDateFormat` 不是线程安全的，禁止作为静态共享实例。  
优先使用 `DateTimeFormatter`（不可变、线程安全）或每次新建；共享可变状态需加锁/使用并发容器。

## R10 状态与枚举比较（严重级别：medium，类别：bug）

枚举/常量比较把常量放前面，或先判空；避免 `order.getStatus().equals(...)` 在 null 时抛 NPE。  
状态流转要明确合法路径，禁止从终态（如 CANCELLED）再次流转。

## R11 测试与验证（严重级别：low，类别：test）

新增/修改业务逻辑应有对应测试：正常路径、边界、异常路径。  
测试要能复现问题；不要只测 happy path；不要为了覆盖率写无意义断言。

## R12 可维护性（严重级别：low，类别：style）

避免魔法数字/重复字符串；提取有语义的常量。  
方法保持单一职责；命名表达意图；不要引入未使用的常量/字段（会造成死代码）。
