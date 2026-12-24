# Credit note — Shree Ganesh Polymers

**Provisional view: yes, with conditions; no final offer until verification.** The export records ₹6,55,78,062.50 in ex-GST sales across Dec 2025–Nov 2026, averaging ₹54.65 lakh a month. Sales fell from ₹53.28 lakh in May to ₹46.77 lakh in June (12.22%), then rose slightly to ₹47.51 lakh in July. The data shows the change, not its cause. The top three customers contribute 47.92% of sales, making concentration a material risk.

Receivables total ₹1,05,77,473.39 across 34 open invoices: ₹64,51,075.34 aged 0–30 days, ₹28,90,130.93 aged 31–60, ₹5,01,511.80 aged 61–90 and ₹7,34,755.32 aged over 90 as of 29 Nov 2026. These are ages, not overdue balances; no contractual terms are supplied. Ashoka Auto Components alone accounts for ₹25,55,159.61 outstanding. Verify collectability, especially larger aged invoices, before lending.

The existing term loan began at ₹28 lakh. The export shows ₹13.20 lakh of principal repaid and ₹2,52,426 interest paid, leaving approximately ₹14.80 lakh principal. Historical monthly debt service averaged ₹1,31,035.50. At an **assumed** 12% annual rate over 60 months, the proposed ₹45 lakh loan has an EMI of ₹1,00,100.01 and combined monthly service of about ₹2,31,135.51. Historical average net cash movement was ₹3,53,391.20 a month, leaving an illustrative ₹2,53,291.19 after the proposed EMI. A 20% receipts reduction turns this sensitivity negative (about ₹8.60 lakh a month after EMI). Net cash movement is not profit or formal DSCR.

The ₹45 lakh loan is assumed to fund 75% of a ₹60 lakh machine, with ₹15 lakh (25%) contributed by Mr. Kulkarni. The machine price and owner contribution are planning assumptions because the brief has no quotation. The Tally ledger `Capital - Rajesh Mehta` refers to the same owner, Mr. Kulkarni; its opening balance does not establish that this contribution is available now.

**Conditions before an offer:** obtain current bank statements and a lender statement for the existing loan; check tax filings against sales; get customer payment terms and confirmations for major invoices; review signed machine quotation, expected incremental production and orders, collateral and evidence of the ₹15 lakh owner contribution. The largest unresolved issue is whether collections and operating cash remain strong enough through a weaker month. The lender should decide after verification.

# AI architecture and product choices

The owner sees sales, collections, cash and an interactive loan planner first, in plain language. The lender sees a compact credit summary, evidence detail and requests, with unshared sections withheld. The owner can grant or revoke eight data categories; the lender can request more. Both assistants use the same database calculations, but each call is limited by current sharing. The AI explains tool results and never computes authoritative numbers or decides the loan. See `docs/ARCHITECTURE.md` for the component diagram, data flow and controls.

We omitted contractual overdue labels, formal DSCR, automatic approval and claims about why sales moved because the export does not support them. With a real owner and credit officer, next test whether the collection list leads to sensible calls, whether the sharing labels are understood, and whether the credit officer can find the key verification gaps inside 20 minutes.
