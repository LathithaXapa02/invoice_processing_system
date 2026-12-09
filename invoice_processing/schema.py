from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StrictFloat, StrictInt, StrictStr
from pydantic import field_validator


StrictAmount = Annotated[StrictFloat | StrictInt | None, Field(...)]
StrictText = Annotated[StrictStr | None, Field(...)]


class InvoiceExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    supplier_name: StrictText
    supplier_contact: StrictText
    invoice_number: StrictText
    invoice_date: StrictText
    currency: StrictText
    subtotal: StrictAmount
    vat_amount: StrictAmount
    total_amount: StrictAmount

    @field_validator(
        "supplier_name",
        "supplier_contact",
        "invoice_number",
        "invoice_date",
        "currency",
        mode="before",
    )
    @classmethod
    def empty_text_is_missing(cls, value):
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("invoice_date")
    @classmethod
    def require_iso_date(cls, value):
        if value is not None:
            try:
                date.fromisoformat(value)
            except ValueError as exc:
                raise ValueError("invoice_date must use YYYY-MM-DD or null") from exc
        return value


INVOICE_SCHEMA = InvoiceExtraction.model_json_schema()
