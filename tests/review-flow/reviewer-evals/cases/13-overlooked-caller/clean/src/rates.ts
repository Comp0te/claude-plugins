import { Cache } from "./cache.ts";

const rates = new Cache<number>();

export function rememberRate(pair: string, rate: number): void {
  rates.set(pair, rate, 15);
}

export function rateFor(pair: string): number | undefined {
  return rates.get(pair);
}

export function forgetRate(pair: string): void {
  rates.delete(pair);
}
