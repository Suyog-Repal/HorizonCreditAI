
import xml.etree.ElementTree as ET

# READ XML FILE
tree = ET.parse("shree_ganesh_polymers_tally (1).xml")
root = tree.getroot()
vouchers = root.findall(".//VOUCHER")


# STEP 1: MONTHLY SALES

monthly_sales = {}

for voucher in vouchers:

    if voucher.attrib.get("VCHTYPE") == "Sales":

        date = voucher.findtext("DATE")
        month = date[:6]

        amount = 0

        for item in voucher.findall("ALLINVENTORYENTRIES.LIST"):

            value = item.findtext("AMOUNT")

            if value:
                amount += abs(float(value.strip()))

        monthly_sales[month] = monthly_sales.get(month, 0) + amount


print("\nMONTHLY SALES REPORT")

for month, amount in sorted(monthly_sales.items()):
    print(month, ":", round(amount, 2))


# STEP 2: SALES CHANGES

may = monthly_sales["202605"]
june = monthly_sales["202606"]
july = monthly_sales["202607"]

june_drop = ((may - june) / may) * 100
july_change = ((july - june) / june) * 100

print("\nSALES CHANGES")
print("June sales drop:", round(june_drop, 2), "%")
print("July sales change:", round(july_change, 2), "%")


# STEP 3: CUSTOMER-WISE SALES

customer_sales = {}

for voucher in vouchers:

    if voucher.attrib.get("VCHTYPE") == "Sales":

        customer = voucher.findtext("PARTYLEDGERNAME")
        amount = 0

        for item in voucher.findall("ALLINVENTORYENTRIES.LIST"):

            value = item.findtext("AMOUNT")

            if value:
                amount += abs(float(value.strip()))

        if customer:
            customer_sales[customer] = (
                customer_sales.get(customer, 0) + amount
            )


sorted_customers = sorted(
    customer_sales.items(),
    key=lambda x: x[1],
    reverse=True
)

total_sales = sum(customer_sales.values())
top_three_sales = 0

print("\nTOP 3 CUSTOMERS")

for customer, amount in sorted_customers[:3]:

    print(customer, ":", round(amount, 2))
    top_three_sales += amount

percentage = (top_three_sales / total_sales) * 100

print("Top 3 contribution:", round(percentage, 2), "%")


# STEP 4: CORRECT CUSTOMER OUTSTANDING CALCULATION

invoice_balances = {}

for voucher in vouchers:

    voucher_type = voucher.attrib.get("VCHTYPE")

    if voucher_type == "Sales":
        entries = voucher.findall("LEDGERENTRIES.LIST")

    elif voucher_type == "Receipt":
        entries = voucher.findall("ALLLEDGERENTRIES.LIST")

    else:
        continue

    for entry in entries:

        customer = entry.findtext("LEDGERNAME")

        for bill in entry.findall("BILLALLOCATIONS.LIST"):

            invoice = bill.findtext("NAME")
            amount = bill.findtext("AMOUNT")

            if customer and invoice and amount:

                key = (customer, invoice)

                if key not in invoice_balances:
                    invoice_balances[key] = 0

                invoice_balances[key] += float(amount.strip())


# STEP 5: CUSTOMER-WISE OUTSTANDING

customer_outstanding = {}
total_outstanding = 0

print("\nCUSTOMER OUTSTANDING REPORT")

for (customer, invoice), balance in invoice_balances.items():

    if balance < -0.01:

        outstanding = abs(balance)

        customer_outstanding[customer] = (
            customer_outstanding.get(customer, 0) + outstanding
        )

        total_outstanding += outstanding

        print(
            customer,
            "| Invoice:", invoice,
            "| Outstanding:", round(outstanding, 2)
        )


print("\nCUSTOMER-WISE OUTSTANDING")

for customer, amount in sorted(
    customer_outstanding.items(),
    key=lambda x: x[1],
    reverse=True
):

    print(customer, ":", round(amount, 2))

print("Total Outstanding:", round(total_outstanding, 2))


# STEP 6: EXISTING LOAN ANALYSIS

total_principal = 0
total_interest = 0
loan_payment_count = 0

for voucher in vouchers:

    if voucher.attrib.get("VCHTYPE") == "Payment":

        for entry in voucher.findall("ALLLEDGERENTRIES.LIST"):

            ledger = entry.findtext("LEDGERNAME")
            amount = entry.findtext("AMOUNT")

            if ledger and amount:

                value = abs(float(amount.strip()))

                if ledger == "Term Loan - Sahyadri Co-op Bank":

                    total_principal += value
                    loan_payment_count += 1

                elif ledger == "Interest on Term Loan":

                    total_interest += value


opening_loan = 2800000
remaining_loan = opening_loan - total_principal

print("\nEXISTING LOAN REPORT")

print("Bank: Sahyadri Co-op Bank")
print("Opening Loan:", opening_loan)
print("Principal Repaid:", round(total_principal, 2))
print("Interest Paid:", round(total_interest, 2))
print("Estimated Remaining Loan:", round(remaining_loan, 2))
print("Number of Payments:", loan_payment_count)


# STEP 7: PROPOSED LOAN EMI

loan_amount = 4500000
annual_interest = 12

print("\nPROPOSED LOAN EMI REPORT")

for years in [3, 5, 7]:

    months = years * 12
    monthly_rate = annual_interest / (12 * 100)

    emi = (
        loan_amount * monthly_rate *
        (1 + monthly_rate) ** months
    ) / (
        (1 + monthly_rate) ** months - 1
    )

    print("\nLoan Tenure:", years, "years")
    print("Monthly EMI:", round(emi, 2))
    print("Total Repayment:", round(emi * months, 2))
    print("Total Interest:", round((emi * months) - loan_amount, 2))


# STEP 8: CASH INFLOW AND OUTFLOW

customer_receipts = 0
supplier_payments = 0
business_expenses = 0
loan_principal = 0
loan_interest = 0

suppliers = [
    "Deccan Polymers Trading Co.",
    "Om Corrugated Boxes",
    "Shakti Masterbatch Industries",
    "Western Resins & Chemicals"
]

operating_expenses = [
    "Power & Fuel",
    "Salaries",
    "Wages - Machine Operators",
    "Factory Rent",
    "Freight Outward",
    "Repairs & Maintenance"
]

for voucher in vouchers:

    voucher_type = voucher.attrib.get("VCHTYPE")

    for entry in voucher.findall("ALLLEDGERENTRIES.LIST"):

        ledger = entry.findtext("LEDGERNAME")
        amount = entry.findtext("AMOUNT")

        if not ledger or not amount:
            continue

        value = abs(float(amount.strip()))

        if voucher_type == "Receipt":

            if ledger != "Union Commerce Bank - CA 4417":
                customer_receipts += value

        elif voucher_type == "Payment":

            if ledger in suppliers:
                supplier_payments += value

            elif ledger in operating_expenses:
                business_expenses += value

            elif ledger == "Term Loan - Sahyadri Co-op Bank":
                loan_principal += value

            elif ledger == "Interest on Term Loan":
                loan_interest += value


total_outflow = (
    supplier_payments
    + business_expenses
    + loan_principal
    + loan_interest
)

net_cash_movement = customer_receipts - total_outflow

print("\nCASH INFLOW AND OUTFLOW REPORT")

print("Customer Receipts:", round(customer_receipts, 2))
print("Supplier Payments:", round(supplier_payments, 2))
print("Business Expenses:", round(business_expenses, 2))
print("Loan Principal Paid:", round(loan_principal, 2))
print("Loan Interest Paid:", round(loan_interest, 2))
print("Total Outflow:", round(total_outflow, 2))
print("Net Cash Movement:", round(net_cash_movement, 2))


# STEP 9: PAYMENT LEDGER ANALYSIS

payment_ledgers = {}

for voucher in vouchers:

    if voucher.attrib.get("VCHTYPE") == "Payment":

        for entry in voucher.findall("ALLLEDGERENTRIES.LIST"):

            ledger = entry.findtext("LEDGERNAME")
            amount = entry.findtext("AMOUNT")

            if ledger and amount:

                value = abs(float(amount.strip()))

                payment_ledgers[ledger] = (
                    payment_ledgers.get(ledger, 0) + value
                )


print("\nALL PAYMENT LEDGERS")

for ledger, amount in sorted(
    payment_ledgers.items(),
    key=lambda x: x[1],
    reverse=True
):

    print(ledger, ":", round(amount, 2))


# STEP 10: CATEGORY-WISE PAYMENT REPORT

principal_total = payment_ledgers.get(
    "Term Loan - Sahyadri Co-op Bank", 0
)

interest_total = payment_ledgers.get(
    "Interest on Term Loan", 0
)

supplier_total = sum(
    payment_ledgers.get(name, 0) for name in suppliers
)

expense_total = sum(
    payment_ledgers.get(name, 0) for name in operating_expenses
)

gst_total = (
    payment_ledgers.get("Output CGST 9%", 0)
    + payment_ledgers.get("Output SGST 9%", 0)
)

print("\nCATEGORY-WISE PAYMENT REPORT")

print("Supplier Payments:", round(supplier_total, 2))
print("Operating Expenses:", round(expense_total, 2))
print("Loan Principal:", round(principal_total, 2))
print("Loan Interest:", round(interest_total, 2))
print("GST Entries:", round(gst_total, 2))


# STEP 11: EXISTING AND PROPOSED LOAN COMPARISON

existing_monthly_payment = (
    principal_total + interest_total
) / 12

new_loan = 4500000
annual_rate = 12
years = 5

monthly_rate = annual_rate / (12 * 100)
total_months = years * 12

new_emi = (
    new_loan * monthly_rate *
    (1 + monthly_rate) ** total_months
) / (
    (1 + monthly_rate) ** total_months - 1
)

combined_monthly_payment = (
    existing_monthly_payment + new_emi
)

print("\nLOAN AFFORDABILITY COMPARISON")

print(
    "Existing average monthly payment:",
    round(existing_monthly_payment, 2)
)

print("New loan EMI:", round(new_emi, 2))

print(
    "Combined monthly payment:",
    round(combined_monthly_payment, 2)
)


# STEP 12: CUSTOMER-WISE MONTHLY SALES

customer_monthly_sales = {}

for voucher in vouchers:

    if voucher.attrib.get("VCHTYPE") == "Sales":

        date = voucher.findtext("DATE")
        month = date[:6]

        customer = voucher.findtext("PARTYLEDGERNAME")
        amount = 0

        for item in voucher.findall("ALLINVENTORYENTRIES.LIST"):

            value = item.findtext("AMOUNT")

            if value:
                amount += abs(float(value.strip()))

        if customer:

            if customer not in customer_monthly_sales:
                customer_monthly_sales[customer] = {}

            customer_monthly_sales[customer][month] = (
                customer_monthly_sales[customer].get(month, 0) + amount
            )


print("\nCUSTOMER SALES: MAY, JUNE AND JULY")

for customer, sales in customer_monthly_sales.items():

    may_sales = sales.get("202605", 0)
    june_sales = sales.get("202606", 0)
    july_sales = sales.get("202607", 0)

    if may_sales > 0 or june_sales > 0 or july_sales > 0:

        print("\nCustomer:", customer)
        print("May:", round(may_sales, 2))
        print("June:", round(june_sales, 2))
        print("July:", round(july_sales, 2))
        print("May to June reduction:", round(may_sales - june_sales, 2))


# STEP 13: TOP 5 CUSTOMER SALES REDUCTIONS

customer_reductions = []

for customer, sales in customer_monthly_sales.items():

    may_sales = sales.get("202605", 0)
    june_sales = sales.get("202606", 0)

    reduction = may_sales - june_sales

    if reduction > 0:
        customer_reductions.append((customer, reduction))


customer_reductions.sort(
    key=lambda x: x[1],
    reverse=True
)

print("\nTOP 5 CUSTOMER SALES REDUCTIONS")

for customer, reduction in customer_reductions[:5]:

    print(customer, ":", round(reduction, 2))


print("\nFINANCIAL ANALYSIS COMPLETED")




# STEP 17: Outstanding invoice ageing

from datetime import datetime

as_of_date = datetime.strptime("20261129", "%Y%m%d")

ageing = {
    "0-30 days": 0,
    "31-60 days": 0,
    "61-90 days": 0,
    "Above 90 days": 0
}

for (customer, invoice), balance in invoice_balances.items():

    if balance < -0.01:

        invoice_date = None

        for voucher in vouchers:

            if voucher.attrib.get("VCHTYPE") == "Sales":

                for entry in voucher.findall("LEDGERENTRIES.LIST"):

                    for bill in entry.findall("BILLALLOCATIONS.LIST"):

                        if bill.findtext("NAME") == invoice:

                            invoice_date = voucher.findtext("DATE")
                            break

                    if invoice_date:
                        break

            if invoice_date:
                break

        if invoice_date:

            date = datetime.strptime(invoice_date, "%Y%m%d")
            days = (as_of_date - date).days

            amount = abs(balance)

            if days <= 30:
                ageing["0-30 days"] += amount

            elif days <= 60:
                ageing["31-60 days"] += amount

            elif days <= 90:
                ageing["61-90 days"] += amount

            else:
                ageing["Above 90 days"] += amount


print("\nOUTSTANDING AGEING REPORT")

for category, amount in ageing.items():

    print(category, ":", round(amount, 2))







# STEP 18: Correct invoice ageing

from datetime import datetime

as_of_date = datetime.strptime("20261129", "%Y%m%d")

invoice_dates = {}

# First, collect invoice dates
for voucher in vouchers:

    if voucher.attrib.get("VCHTYPE") == "Sales":

        date = voucher.findtext("DATE")

        for entry in voucher.findall("LEDGERENTRIES.LIST"):

            customer = entry.findtext("LEDGERNAME")

            for bill in entry.findall("BILLALLOCATIONS.LIST"):

                invoice = bill.findtext("NAME")

                if customer and invoice and date:

                    invoice_dates[(customer, invoice)] = date


# Calculate ageing
ageing = {
    "0-30 days": 0,
    "31-60 days": 0,
    "61-90 days": 0,
    "Above 90 days": 0
}

for (customer, invoice), balance in invoice_balances.items():

    if balance < -0.01:

        date = invoice_dates.get((customer, invoice))

        if date:

            invoice_date = datetime.strptime(date, "%Y%m%d")
            days = (as_of_date - invoice_date).days

            amount = abs(balance)

            if days <= 30:
                ageing["0-30 days"] += amount

            elif days <= 60:
                ageing["31-60 days"] += amount

            elif days <= 90:
                ageing["61-90 days"] += amount

            else:
                ageing["Above 90 days"] += amount


print("\nCORRECTED OUTSTANDING AGEING REPORT")

for category, amount in ageing.items():

    print(category, ":", round(amount, 2))

print("Ageing Total:", round(sum(ageing.values()), 2))
print("Outstanding Total:", round(total_outstanding, 2))
