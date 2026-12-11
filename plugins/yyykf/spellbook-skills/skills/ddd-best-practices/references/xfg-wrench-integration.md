# xfg-wrench 设计模式框架接入指南

> 本文档面向**已依赖 xfg-wrench 的项目**（小傅哥 bugstack 系脚手架的标配组件），讲清楚框架的接入惯例与选型告诫。
>
> **适用判定**：项目 pom 直接依赖 `cn.bugstack.wrench:xfg-wrench-starter-design-framework`，或经 `xfg-wrench-bom` import 引入，或代码中出现 `cn.bugstack.wrench` 的 import。**不满足判定的绿地项目**做模式选型与手写实现，请回 [design-patterns.md](design-patterns.md)。

## 目录

- [框架概览与版本注意](#框架概览与版本注意)
- [规则树（tree 包）：四步接入范式](#规则树tree-包四步接入范式)
- [责任链（link 包）：model1 vs model2 选型](#责任链link-包model1-vs-model2-选型)
- [DCC 动态配置与限流速查](#dcc-动态配置与限流速查)
- [常见错误](#常见错误)

## 框架概览与版本注意

`design-framework` 是**纯类库**：核心源码约 470 行、零 Spring API 依赖（仅 lombok）、无自动装配、不向容器塞任何 Bean。因此：

- Boot 2.7 / JDK 8 编译的产物可以直接用于 Spring Boot 3 / jakarta 项目（bugstack 系项目已实证）
- 框架类可以出现在 domain 层——它属于 project-structure.md「哪些框架可以进 domain」中的**领域语言型**（纯抽象、零容器依赖）

**统一三泛型契约**贯穿规则树与责任链：`<T 入参, D 上下文, R 返回>`，执行签名一律 `R apply(T, D)`。框架只锁“流程形状”，数据形状全部留给使用方泛型化。一个体现取舍功力的细节：tree 的 D 无界（业务上下文完全自由），link model2 的 D 有界 `D extends DynamicContext`（框架需要 proceed 标志控制链中断）——**泛型约束只在必要处收紧**。

版本注意：bugstack 系业务项目普遍用 `3.0.0`，开源仓库源码为 `3.0.2`（无破坏性差异），线上另有 `3.3.0` 的 task-job 等组件。两种引入姿势：

```xml
<!-- 姿势一：直接依赖 -->
<dependency>
    <groupId>cn.bugstack.wrench</groupId>
    <artifactId>xfg-wrench-starter-design-framework</artifactId>
    <version>3.0.0</version>
</dependency>

<!-- 姿势二：BOM 统一版本，模块内引用免版本号 -->
<dependency>
    <groupId>cn.bugstack.wrench</groupId>
    <artifactId>xfg-wrench-bom</artifactId>
    <version>3.0.0</version>
    <type>pom</type>
    <scope>import</scope>
</dependency>
```

## 规则树（tree 包）：四步接入范式

核心抽象三件：`StrategyMapper<T,D,R>.get()`（决定下一节点）、`StrategyHandler<T,D,R>.apply()`（受理业务）、`AbstractStrategyRouter` 同时实现两者——`router()` 的逻辑是 `get()` 命中则调用其 `apply()`，未命中走 `defaultStrategyHandler`（`StrategyHandler.DEFAULT` 是 `(T, D) -> null` 的空对象兜底，可 `@Setter` 替换）。

`AbstractMultiThreadStrategyRouter` 在此之上固化模板方法：`apply() = multiThread()（异步并行加载数据）→ doApply()（业务受理）`，两者均为抽象方法。

bugstack 系项目的接入结构**高度一致**（四步），新增/修改节点时照此结构：

### 第 1 步：业务侧中间 Support 抽象类

```java
public abstract class AbstractXxxSupport
        extends AbstractMultiThreadStrategyRouter<XxxCommandEntity, DefaultXxxFactory.DynamicContext, String> {

    @Override
    protected void multiThread(XxxCommandEntity entity, DefaultXxxFactory.DynamicContext ctx) {
        // 缺省空实现：大多数节点不需要并行加载；需要的节点自行重写
    }
}
```

Support 类沉淀本流程的公共能力（日志、公共校验、工具方法），并把三泛型一次性定死，节点不再重复声明。

### 第 2 步：节点继承 Support，实现 doApply + get

```java
@Slf4j
@Service("xxxVerifyNode")   // 显式 Bean 名是惯例，工厂与节点互引按名注入
public class VerifyNode extends AbstractXxxSupport {

    @Resource
    private CheckNode checkNode;        // @Autowired/@Resource 注入下一节点，节点互引成树
    @Resource
    private EndNode endNode;

    @Override
    protected String doApply(XxxCommandEntity entity, DefaultXxxFactory.DynamicContext ctx) throws Exception {
        // 1. 干本节点的活（校验、取数、写 ctx）
        // 2. 调 router() 把执行权交给 get() 选出的下一节点
        return router(entity, ctx);
    }

    @Override
    public StrategyHandler<XxxCommandEntity, DefaultXxxFactory.DynamicContext, String> get(
            XxxCommandEntity entity, DefaultXxxFactory.DynamicContext ctx) {
        // 按上下文分支返回下一节点；终点节点返回 defaultStrategyHandler
        return ctx.isPass() ? checkNode : endNode;
    }
}
```

需要并行加载数据的节点重写 `multiThread`：

```java
@Override
protected void multiThread(XxxCommandEntity entity, DefaultXxxFactory.DynamicContext ctx) {
    CompletableFuture<AccountVO> accountF =
            CompletableFuture.supplyAsync(() -> accountRepository.query(entity.getUserId()), threadPoolExecutor);
    CompletableFuture<ActivityVO> activityF =
            CompletableFuture.supplyAsync(() -> activityRepository.query(entity.getActivityId()), threadPoolExecutor);
    CompletableFuture.allOf(accountF, activityF)
            .thenRun(() -> { ctx.setAccount(accountF.join()); ctx.setActivity(activityF.join()); })
            .join();
}
```

（线程池由 app 层配置化装配，见 code-templates.md「并行数据装配」；`allOf` 必须传全部 future。）

### 第 3 步：工厂只暴露根节点，内嵌静态 DynamicContext

```java
@Service
public class DefaultXxxFactory {

    private final RootNode rootNode;

    public DefaultXxxFactory(RootNode rootNode) {
        this.rootNode = rootNode;
    }

    public StrategyHandler<XxxCommandEntity, DynamicContext, String> strategyHandler() {
        return rootNode;
    }

    /** 流程上下文：跨节点传递的状态都收在这里 */
    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    public static class DynamicContext {
        private boolean pass;
        private AccountVO account;
        private ActivityVO activity;
    }
}
```

### 第 4 步：调用

```java
String result = defaultXxxFactory.strategyHandler()
        .apply(commandEntity, new DefaultXxxFactory.DynamicContext());
```

**规则树放哪一层**：装配类流程（构建领域能力，如 Agent 装配）留 domain；协议/技术编排类流程（会话建立、消息分发）放 case/application——这是 bugstack 系项目自身的演进共识。

**与本 skill 手写 FlowEngine 的关系**：语义等价（节点决定下一步 + 上下文流转 + 工厂装配）。已有 wrench 依赖就用框架版，不要平行手写；无依赖的项目用 design-patterns.md 的 FlowEngine（含受控循环变体与步数护栏——wrench 的 tree 没有内置 maxSteps，循环型流程在节点/上下文里自行加步数预算与 stopReason，做法同 design-patterns.md「受控循环变体」）。

## 责任链（link 包）：model1 vs model2 选型

| 维度 | model1（单实例链） | model2（多实例命名链） |
|---|---|---|
| 结构 | 节点持私有 `next` 字段，`appendNext` 串接 | 链结构外置为 `BusinessLinkedList` 容器，节点无状态 |
| 节点复用 | **单实例只能属一条链**（next 被后组的链覆盖） | 同一节点实例可装进多条命名链 |
| 控制流 | 节点内调 `next()` 放行 | `DynamicContext.proceed` 标志：`next()` 放行 / `stop(result)` 带值中断 |
| 装配 | 工厂方法 `nodeA.appendNext(nodeB)` 返回头节点 | `new LinkArmory<>("链名", handler...)` 产出命名链，`@Bean("链名")` + `@Resource(name)` 注入 |
| 组合 | 无 | **链即节点**：`BusinessLinkedList` 自身实现 `ILogicHandler`，整条链可嵌入更大的链 |

**与本 skill「勿在节点上挂 next 字段」原则（design-patterns.md 责任链一节）的关系**：model1 的节点持 `next` 正是该原则针对的形态。它在 wrench 语境下能工作的前提很窄——**启动期在工厂里一次性组链、此后链型不变、节点不共享进第二条链**。满足这三条时它是“装配期例外”；任何一条不满足（运行时按规则码动态组链、节点要跨链复用），一律用 model2 或本 skill 的不可变 Pipeline。**默认选 model2**。

model2 业务侧要点：

```java
// 1. 业务上下文必须继承框架 DynamicContext（proceed 标志所需）
public static class XxxDynamicContext extends DynamicContext { private String stage; }

// 2. 处理器实现 ILogicHandler；next() 放行，stop() 带结果中断
@Service
public class RuleLogic201 implements ILogicHandler<String, XxxDynamicContext, XxxEntity> {
    public XxxEntity apply(String request, XxxDynamicContext ctx) {
        if (hit(request)) return stop(ctx, XxxEntity.fallback());
        return next(request, ctx);
    }
}

// 3. 工厂装配命名链；同批 handler 可组装出多条不同的链
@Bean("tradeRuleFilter")
public BusinessLinkedList<String, XxxDynamicContext, XxxEntity> tradeRuleFilter(
        RuleLogic201 rule201, RuleLogic202 rule202) {
    return new LinkArmory<>("交易规则过滤链", rule201, rule202).getLogicLink();
}

// 4. 使用方按名精确注入
@Resource(name = "tradeRuleFilter")
private BusinessLinkedList<String, XxxDynamicContext, XxxEntity> tradeRuleFilter;
```

## DCC 动态配置与限流速查

> bugstack 系业务项目目前普遍**只用 design-framework 的 tree 包**，DCC 与限流使用频率低，此处仅留最小速查。

**dynamic-config-center**（分布式动态配置，Redis 发布订阅广播热更新）：

1. yml 配置 `xfg.wrench.config.system`（系统名，Redis key 与频道按系统隔离）与 `xfg.wrench.config.register.host/port/password`（DCC 自建独立的命名 RedissonClient，与业务方 Redisson 隔离防冲突）
2. 任意 Spring Bean 的 String 字段标 `@DCCValue("downgradeSwitch:0")`——**冒号后默认值必填**
3. 调整配置：注入 `RTopic dynamicConfigCenterRedisTopic`，`publish(new AttributeVO("downgradeSwitch", "4"))`，全实例实时生效
4. 注意：Boot 2.x 的 `spring.factories` 自动装配；生产级配置中心需求（权限、审计、灰度）用 Nacos/Apollo，DCC 定位是轻量开关

**rate-limiter**（注解式限流 + 拉黑 + 降级）：

```java
@RateLimiterAccessInterceptor(key = "userId", permitsPerSecond = 1.0d,
        blacklistCount = 1, fallbackMethod = "drawErrorRateLimiter")
public Response<DrawResult> draw(DrawRequest request) { ... }

// 降级方法：同类中、同参数签名
public Response<DrawResult> drawErrorRateLimiter(DrawRequest request) { ... }
```

按入参字段值限频（Guava RateLimiter 令牌桶），超 `blacklistCount` 拉黑 24h；黑名单是**本地 Guava Cache**，多实例部署时各实例独立计数，分布式拉黑需自行改造记 Redis。它对 DCC 仅 provided 依赖：引入 DCC 后限流开关自动成为可热调配置（`rateLimiterSwitch`）。

## 常见错误

- **有框架依赖还手写平行 FlowEngine / 责任链骨架**：先查 pom/import，有 `cn.bugstack.wrench` 就复用框架与本项目既有 Support/Factory 结构
- **model1 节点复用进多条链**：`next` 字段被最后一次组链覆盖，先组的链静默串线——需要复用一律 model2
- **model2 业务上下文忘记 `extends DynamicContext`**：编译期泛型报错的高发点；`proceed` 标志是框架控制链中断的依据
- **不需要并行加载的节点没给 `multiThread` 空实现**：在业务侧 Support 抽象类统一给空实现，不要每个节点重复写
- **节点 `doApply` 干完活忘调 `router()`**：流程在该节点静默终止；终点节点的 `get()` 返回 `defaultStrategyHandler` 而不是 null
- **循环型流程不加步数预算**：wrench tree 没有内置 maxSteps，ReAct 式回环流程要在上下文自带步数计数与显式终止状态（见 design-patterns.md「受控循环变体」）
