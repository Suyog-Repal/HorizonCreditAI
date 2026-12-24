# Financial methodology

Canonical source: `docs/shree_ganesh_polymers_tally.xml`; export ends 29 Nov 2026. All figures use integer paise and are rounded only for display.

| Metric | Calculation and source |
| --- | --- |
| Revenue | Sum `ALLINVENTORYENTRIES.LIST/AMOUNT` on Sales vouchers by voucher date. These are ex-GST item amounts; sales ledger allocations occur inside inventory entries, not ordinary ledger entries. |
| Customer concentration | Group the same sales amounts by `PARTYLEDGERNAME`; top three divided by total sales. |
| Revenue movement | Compare adjacent months and group customer sales changes to identify contributions. A customer reduction is not evidence of why an order changed. One 12-month period cannot establish a repeating seasonal pattern. |
| Receivables | Sum signed bill allocations by `(debtor ledger, exact reference)`. `New Ref` invoices are negative and `Agst Ref` receipts positive. Negative remaining balances are outstanding. |
| Invoice age | Export end date minus matched sales invoice date. No contractual due dates or terms are in this export, so age is not overdue status. |
| Payment duration | Receipt date minus sales invoice date for exact matched references; average per customer. Partial payments would need amount-weighted analysis. |
| Cash movement | Opening bank and cash debit balances are reversed to positive. Receipt bank/cash entries are negative; payment bank/cash entries positive. Closing is opening plus inflows less outflows. |
| Existing debt | Secured Loan opening credit less principal debit entries on Payment vouchers. Interest ledger is separate. Monthly service is principal plus interest payments. |
| New EMI | Reducing balance `P*r*(1+r)^n / ((1+r)^n-1)`, with monthly rate annual percentage divided by 1200. Zero rate is `P/n`. |
| Machine funding | The ₹45 lakh requested loan is assumed to cover 75% of a ₹60 lakh machine; Mr. Kulkarni contributes an assumed ₹15 lakh (25%). The brief does not provide a machine quotation or evidence of available funds. Planner changes keep the 75:25 split as an illustrative assumption. |
| Affordability | Historical average net cash movement minus hypothetical new EMI. A 20% receipts reduction is a sensitivity. Neither is a formal DSCR or cash forecast. |

The source ledger `Capital - Rajesh Mehta` and the brief's Mr. Kulkarni refer to the same owner. The ledger name is preserved in the imported Tally record for traceability. Its opening balance is not evidence that ₹15 lakh is currently available for the proposed machine.

The automated reconciliation test parses the XML independently of the database and compares monthly sales, open bill allocation balances, loan principal and interest, and bank cash movement. Voucher numbers are returned as source references where applicable.
