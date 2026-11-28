// The rewrite after the fixes. Rule from the memory loop: port exactly what Python does. Do not guess.
// Known limit: Python writes 1.0 for a float and JavaScript writes 1. The inputs here have no floats.
import { createInterface } from 'node:readline';

function pyDumps(value) {                                // same bytes as Python json.dumps(value)
  if (Array.isArray(value)) return `[${value.map(pyDumps).join(', ')}]`;
  if (value !== null && typeof value === 'object') {
    return `{${Object.entries(value).map(([k, v]) => `${pyDumps(k)}: ${pyDumps(v)}`).join(', ')}}`;
  }
  return JSON.stringify(value).replace(/[\u0080-￿]/g,
    c => '\\u' + c.charCodeAt(0).toString(16).padStart(4, '0'));
}

function run(request) {
  const steps = [];
  const maxTokens = request.max_tokens ?? 1024;
  const ok = typeof request.user === 'string' && maxTokens >= 1;
  steps.push(['accept', [ok ? 'ok' : 'reject']]);
  if (!ok) return steps;
  steps.push(['resolve settings', [String(maxTokens)]]);
  const pieces = [request.system ?? 'You are a recipe helper.', request.user];
  for (const call of request.tool_calls ?? []) pieces.push(pyDumps(call));
  steps.push(['build prompt', pieces]);
  return steps;
}

for await (const line of createInterface({ input: process.stdin })) {
  console.log(JSON.stringify(run(JSON.parse(line))));
}
