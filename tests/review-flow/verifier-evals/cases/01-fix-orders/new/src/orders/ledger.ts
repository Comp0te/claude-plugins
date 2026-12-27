export const ledger = {
  async credit(customerId: string, amount: number): Promise<void> {
    await fetch(`/ledger/${customerId}/credit`, { method: 'POST', body: JSON.stringify({ amount }) })
  },
}
