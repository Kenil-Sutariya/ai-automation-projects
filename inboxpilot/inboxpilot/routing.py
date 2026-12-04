from __future__ import annotations

from .schemas import Category

DEPARTMENT_BY_CATEGORY = {
    Category.CUSTOMER_SUPPORT: "Customer Support",
    Category.SALES_INQUIRY: "Sales",
    Category.INVOICE_PAYMENT: "Finance",
    Category.COMPLAINT: "Customer Care",
    Category.APPOINTMENT: "Scheduling",
    Category.TECHNICAL_ISSUE: "Technical Support",
    Category.SPAM: "Quarantine",
    Category.GENERAL_INQUIRY: "General Office",
}


def route_department(category: Category) -> str:
    return DEPARTMENT_BY_CATEGORY[category]
