// FIRST DRAFT of the rewrite, kept on purpose: shadow.py must find its three differences.
import { createInterface } from 'node:readline';

function run(request) {
  const steps = [];
  const maxTokens = request.max_tokens || 1024;          // bug 1: 0 becomes 1024, so 0 is accepted
  const ok = typeof request.user === 'string' && maxTokens >= 1;
  steps.push(['accept', [ok ? 'ok' : 'reject']]);
  if (!ok) return steps;
  steps.push(['resolve settings', [String(maxTokens)]]);
  const pieces = [request.system ?? 'You are a recipe helper.', request.user];
  for (const call of request.tool_calls ?? []) {
    pieces.push(JSON.stringify(call));                   // bugs 2 and 3: no spaces, no \u escapes
  }
  steps.push(['build prompt', pieces]);
  return steps;
}

for await (const line of createInterface({ input: process.stdin })) {
  console.log(JSON.stringify(run(JSON.parse(line))));
}
