from typing import List, Literal, Optional, Union
from pydantic import BaseModel, Field

class FormEntry(BaseModel):
    form_no: int = Field(..., description="Serial number of the form found")
    reasoning: str = Field(..., description="Explanation of why this section is identified as a distinct form")
    form: str = Field(..., description="Name of the form (e.g., Enrollment Application, Attestation)")

class QualityAssessment(BaseModel):
    reasoning: str = Field(..., description="Reasoning for the quality score based on visual clarity")
    file_quality: Literal["Bad Quality", "Partially Readable / Handwritten", "Printed Good Quality"]

class CheckboxFieldEntry(BaseModel):
    label: str = Field(..., description="The main question or header for the checkbox group (e.g. 'Race', 'Medical History').")
    options: List[str] = Field(..., description="List of all distinct checkbox/radio options available for this question.")

class FormFieldAudit(BaseModel):
    form_name: str = Field(..., description="Name of the form being audited")
    reasoning: str = Field(..., description="Reasoning for identifying these specific fields")
    fields: List[Union[str, CheckboxFieldEntry]] = Field(..., description="List of extractable fields. Use STRING for simple textboxes. Use OBJECT for Checkbox/Radio groups.")
    total_fields: int = Field(..., description="Count of items in the fields list (Question count)")

class DocumentAnalysis(BaseModel):
    header_forms: str = Field("Type of forms", alias="header") 
    forms_list: List[FormEntry]
    
    quality_check: QualityAssessment
    
    fields_extraction: List[FormFieldAudit]
    total_fields_in_file: int = Field(..., description="Total count of extractable fields across all valid forms")
