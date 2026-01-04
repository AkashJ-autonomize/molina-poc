from typing import List, Optional, Union
from pydantic import BaseModel, Field, model_serializer

class FormField(BaseModel):
    label: Optional[str] = Field(None, description="The label or question text.")
    value: Optional[Union[str, int, float, bool]] = Field(None, description="The content. Null if empty.")
    is_selected: Optional[bool] = Field(None, description="True/False for checkboxes/radios.")
    is_signature: Optional[bool] = Field(None, description="True for signature fields.")
    options: Optional[List["FormField"]] = Field(None, description="Sub-options.")

    @model_serializer
    def ser_model(self) -> dict:
        # Custom serialization to enforce 'value' presence but hide others if None
        d = {
            "label": self.label,
            "value": self.value,
        }
        if self.is_selected is not None:
            d["is_selected"] = self.is_selected
        if self.is_signature is not None:
            d["is_signature"] = self.is_signature
        if self.options is not None:
            # Recursively serialize options
            d["options"] = [opt.model_dump() for opt in self.options]
        return d

class Table(BaseModel):
    title: Optional[str] = Field(None, description="Table title")
    headers: List[str] = Field(..., description="Header row")
    rows: List[FormField] = Field(..., description="Data rows. Each row is a FormField where 'label' is the first column's value, and 'options' contains fields for the remaining columns.")

class Section(BaseModel):
    heading: Optional[str] = Field(None, description="Section heading")
    fields: Optional[List[FormField]] = Field(None, description="Form fields")
    tables: Optional[List[Table]] = Field(None, description="Tables")
    subsections: Optional[List["Section"]] = Field(None, description="Subsections")

class PageContent(BaseModel):
    page_number: int = Field(..., description="Page number")
    summary: str = Field(..., description="Page summary")
    sections: List[Section] = Field(..., description="Sections")

class PDFExtractionResult(BaseModel):
    filename: str = Field(..., description="Filename")
    pages: List[PageContent] = Field(..., description="Pages")

FormField.model_rebuild()
Section.model_rebuild()
