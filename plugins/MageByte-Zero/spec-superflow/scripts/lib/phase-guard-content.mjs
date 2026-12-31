export function createPhaseGuardContent({ platformId, format = 'md', alwaysApply = true } = {}) {
  const body = `# spec-superflow — opt-in (${platformId ?? 'plugin'})

Apply this workflow only when the user explicitly requests spec-superflow or the user asks to continue an active change that contains \`.ssf.json\`. Generic proposal, spec, design, task, or contract files are not activation signals. Otherwise ignore this rule and handle the task normally.

Use the requested specialist directly. Use \`workflow-start\` for implementation, delivery, recovery or a general request.
`;
  if (format !== 'mdc' && alwaysApply) return body;
  const frontmatter = alwaysApply
    ? 'description: spec-superflow opt-in workflow guard\nalwaysApply: true'
    : 'alwaysApply: false';
  return `---
${frontmatter}
---

${body}`;
}
