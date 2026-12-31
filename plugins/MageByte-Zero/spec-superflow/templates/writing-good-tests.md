# Writing good tests

Start with 可观察行为. Identify an input, a boundary and an observable result. Use 独立预期 from the requirement or a known example. For a sixth-request limit, exercise requests five, six and seven, plus an existing denial. Repeating the production algorithm in the assertion can conceal the same mistake.

Use 变异检查. Name a plausible defect that would cause the check to fail. If changing the threshold or dropping denial precedence leaves every test green, cover the gap or report it.

A 文本存在断言 can protect a prompt or documentation contract. Test runtime behavior with real inputs and outputs. 纯文档任务不需要虚构单元测试。Check links, examples, rendering or format as appropriate.

When changes to a critical assertion, fixture, default or registration path can hide a real caller, recover the pre-edit expectation from the actual starting revision or snapshot, including user edits. Replay just that assertion on the new implementation in a disposable copy or test overlay. Keep necessary fixture wiring. Never restore over the working tree or repeat live effects. If the original no longer holds, show the authorized contract change and its replacement test or report a regression. If replay is unsafe or impossible, report the gap.
