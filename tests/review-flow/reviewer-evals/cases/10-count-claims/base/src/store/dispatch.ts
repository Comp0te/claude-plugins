import type { Action } from "./actions";

type Handler = (action: Action) => Promise<void>;

let handler: Handler = async (action) => {
  throw new Error(`No handler registered for ${action.type}`);
};

export function setHandler(next: Handler): void {
  handler = next;
}

export function dispatch(action: Action): Promise<void> {
  return handler(action);
}
