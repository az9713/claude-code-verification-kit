# Two-week security pilot (from the enterprise guide, one repository)

- [ ] Rank repositories by sensitivity. Pick a busy, low-stakes one.
- [ ] Vendor review: refusal rates, external action checks, bounded environment, central policy lock,
      security review of agent code, ability to reconstruct an incident.
- [ ] Deploy one central baseline through ONE delivery route. Confirm with `/status`.
- [ ] Strict sandbox, deny rules for credential paths, credential masking or deny, egress allowlist, auto mode.
- [ ] Add the security-guidance plugin. Add hooks for the rules that you cannot write as a permission pattern.
- [ ] Turn on OpenTelemetry export. Keep sandbox and egress logs.
- [ ] List the actions that always need a person: database migrations, IAM and credential changes,
      infrastructure definitions.
- [ ] Run for two weeks. Do not change the policy during the run.
- [ ] Review classifier denials, sandbox blocks, unsandboxed retries, refused egress.
- [ ] Add the allowlist entries that real work needed. Do not relax deny rules.
- [ ] Score the pilot against the questions before a second team starts.
