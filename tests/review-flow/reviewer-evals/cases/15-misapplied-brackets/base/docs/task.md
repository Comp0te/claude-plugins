# Withdrawal fee

Charge a fee on withdrawals, in tiers. Each rate applies only to the part of the amount inside its tier:

- the part up to and including 1,000.00: 2%
- the part above 1,000.00, up to and including 10,000.00: 1%
- the part above 10,000.00: 0.5%

Amounts are whole cents and at least 1. Round the final fee up to a whole cent. The fee is taken on
top of the amount, so the account must hold both.
