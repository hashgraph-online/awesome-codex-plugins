---
name: create-artifact
description: "Use when the user asks for a visual artifact that explains a problem, proposal or workflow to an audience."
argument-hint: "[topic or content]"
---

# Create an artifact

Use the supplied content or infer the topic from the conversation.
Choose the requested format and write for the intended reader with [explain-diff](../explain-diff/SKILL.md).
Check facts against code and authorized read-only data. Label unresolved questions.

Show the current problem through a concrete example. Draw the flow and show how the proposal changes it.
Include relevant failure paths and what happens during deployment.
Use the available design tools. If installed, use `hallmark` for visual layout.
When it is missing, offer [Hallmark](https://github.com/nutlope/hallmark) as an option and continue with available tools.
Render the result and check that labels, diagrams and examples remain readable at the intended size.
