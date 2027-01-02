export interface OrderRow {
  id: string;
  customer: string;
  cents: number;
}

/** The file the finance team downloads from the orders page. */
export function ordersCsv(rows: OrderRow[]): string {
  const body = rows.map((row) => [row.id, row.customer, row.cents].join(","));
  return ["id,customer,cents", ...body].join("\n");
}
