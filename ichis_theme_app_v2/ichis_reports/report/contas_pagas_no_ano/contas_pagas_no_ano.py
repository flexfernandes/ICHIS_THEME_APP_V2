from __future__ import unicode_literals
import frappe
from frappe import _
from frappe.utils import getdate, nowdate

MONTH_NAMES_PT = {
    1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril",
    5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto",
    9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro",
}

MONTH_ABBR_PT = {
    1: "Jan", 2: "Fev", 3: "Mar", 4: "Abr",
    5: "Mai", 6: "Jun", 7: "Jul", 8: "Ago",
    9: "Set", 10: "Out", 11: "Nov", 12: "Dez",
}


def execute(filters=None):
    columns = get_columns()
    data, monthly_totals, supplier_totals = get_data(filters)
    chart = get_chart(monthly_totals)
    return columns, data, None, chart


def get_columns():
    return [
        {
            "label": _("Data"),
            "fieldname": "posting_date",
            "fieldtype": "Date",
            "width": 100,
        },
        {
            "label": _("Documento"),
            "fieldname": "name",
            "fieldtype": "Link",
            "options": "Payment Entry",
            "width": 170,
        },
        {
            "label": _("Fornecedor"),
            "fieldname": "party",
            "fieldtype": "Link",
            "options": "Supplier",
            "width": 160,
        },
        {
            "label": _("Nome do Fornecedor"),
            "fieldname": "party_name",
            "fieldtype": "Data",
            "width": 230,
        },
        {
            "label": _("Referência"),
            "fieldname": "reference_no",
            "fieldtype": "Data",
            "width": 150,
        },
        {
            "label": _("Valor Pago"),
            "fieldname": "paid_amount",
            "fieldtype": "Currency",
            "width": 150,
        },
    ]


def get_data(filters):
    year = int((filters or {}).get("year") or getdate(nowdate()).year)

    payments = frappe.db.sql(
        """
        SELECT
            pe.name,
            pe.posting_date,
            pe.party,
            pe.party_name,
            pe.reference_no,
            pe.paid_amount,
            MONTH(pe.posting_date) AS month_num
        FROM `tabPayment Entry` pe
        WHERE
            pe.payment_type = 'Pay'
            AND pe.party_type = 'Supplier'
            AND pe.docstatus = 1
            AND YEAR(pe.posting_date) = %(year)s
        ORDER BY pe.posting_date, pe.name
        """,
        {"year": year},
        as_dict=True,
    )

    data = []
    monthly_totals = {}   # month_num -> total
    supplier_totals = {}  # party -> {"party_name": ..., "total": ...}

    current_month = None
    month_total = 0.0

    for row in payments:
        month_num = row.month_num

        if month_num != current_month:
            # Close previous month block with subtotal
            if current_month is not None:
                data.append(_subtotal_row(current_month, month_total))

            # Open new month header
            data.append(_header_row(month_num, year))
            current_month = month_num
            month_total = 0.0

        # Detail row
        data.append({
            "posting_date": row.posting_date,
            "name": row.name,
            "party": row.party,
            "party_name": row.party_name,
            "reference_no": row.reference_no or "",
            "paid_amount": row.paid_amount,
        })

        month_total += row.paid_amount
        monthly_totals[month_num] = monthly_totals.get(month_num, 0.0) + row.paid_amount

        if row.party not in supplier_totals:
            supplier_totals[row.party] = {"party_name": row.party_name, "total": 0.0}
        supplier_totals[row.party]["total"] += row.paid_amount

    # Close last month block
    if current_month is not None:
        data.append(_subtotal_row(current_month, month_total))

    # Blank separator
    data.append(_blank_row())

    # Total por fornecedor
    data.append(_section_header("TOTAL POR FORNECEDOR"))

    grand_total = 0.0
    for party, info in sorted(supplier_totals.items(), key=lambda x: -x[1]["total"]):
        data.append({
            "posting_date": None,
            "name": None,
            "party": party,
            "party_name": info["party_name"],
            "reference_no": None,
            "paid_amount": info["total"],
        })
        grand_total += info["total"]

    # Grand total
    data.append(_grand_total_row(grand_total))

    return data, monthly_totals, supplier_totals


# ── helpers ──────────────────────────────────────────────────────────────────

def _header_row(month_num, year):
    return {
        "posting_date": None,
        "name": None,
        "party": None,
        "party_name": f"── {MONTH_NAMES_PT[month_num]} / {year} ──",
        "reference_no": None,
        "paid_amount": None,
        "bold": 1,
    }


def _subtotal_row(month_num, total):
    return {
        "posting_date": None,
        "name": None,
        "party": None,
        "party_name": f"Subtotal {MONTH_NAMES_PT[month_num]}",
        "reference_no": None,
        "paid_amount": total,
        "bold": 1,
        "indent": 1,
    }


def _section_header(label):
    return {
        "posting_date": None,
        "name": None,
        "party": None,
        "party_name": f"{'─' * 6} {label} {'─' * 6}",
        "reference_no": None,
        "paid_amount": None,
        "bold": 1,
    }


def _grand_total_row(total):
    return {
        "posting_date": None,
        "name": None,
        "party": None,
        "party_name": "TOTAL GERAL",
        "reference_no": None,
        "paid_amount": total,
        "bold": 1,
    }


def _blank_row():
    return {
        "posting_date": None,
        "name": None,
        "party": None,
        "party_name": "",
        "reference_no": None,
        "paid_amount": None,
    }


def get_chart(monthly_totals):
    if not monthly_totals:
        return None

    labels = []
    values = []

    for month_num in sorted(monthly_totals.keys()):
        labels.append(MONTH_ABBR_PT[month_num])
        values.append(monthly_totals[month_num])

    return {
        "data": {
            "labels": labels,
            "datasets": [
                {
                    "name": _("Valor Pago (R$)"),
                    "values": values,
                }
            ],
        },
        "type": "bar",
        "fieldtype": "Currency",
        "colors": ["#5e64ff"],
        "title": _("Contas Pagas por Mês"),
        "barOptions": {"stacked": False},
        "axisOptions": {"xIsSeries": True},
    }
