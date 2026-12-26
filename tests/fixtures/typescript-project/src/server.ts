// Deliberate Layer 3/5 fixture: prototype pollution & unvalidated user object merge.
export function mergeConfig(target: Record<string, any>, input: Record<string, any>) {
  for (const key of Object.keys(input)) {
    target[key] = input[key];
  }
  return target;
}

export function runAuthCheck(token: string) {
  return Boolean(token);
}
