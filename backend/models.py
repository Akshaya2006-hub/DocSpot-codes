# models.py

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List, Dict, Any

# --- NEW MEDICATION MODEL ---
# This class defines the structure for a single medication.
class Medication(BaseModel):
    medication: str
    dosage: str
    frequency: str
    purpose: str

class VitalSigns(BaseModel):
    """Vital signs from smartwatch and manual input"""
    heart_rate: Optional[int] = None
    blood_oxygen: Optional[float] = None
    spo2: Optional[float] = None
    temperature: Optional[float] = None
    systolic_bp: Optional[int] = None
    diastolic_bp: Optional[int] = None
    respiratory_rate: Optional[int] = None
    weight: Optional[float] = None
    height_in_inches: Optional[int] = None
    timestamp: datetime = Field(default_factory=datetime.now)

class PatientDemographics(BaseModel):
    age: Optional[int] = None
    gender: Optional[str] = None
    allergies: Optional[List[str]] = Field(default_factory=list)

class InteractiveQuestion(BaseModel):
    question_id: str
    question_text: str
    question_type: str
    options: Optional[List[Dict[str, Any]]] = None
    category: str
    medical_context: Optional[str] = None
    is_required: bool = True
    input_fields: Optional[List[Dict[str, Any]]] = None
    required_fields: Optional[List[str]] = None

class MedicalQuery(BaseModel):
    user_message: Optional[str] = None
    session_id: str = Field(default="default_session")
    question_responses: Dict[str, Any] = Field(default_factory=dict)
    vital_signs: Optional[VitalSigns] = None

class Prescription(BaseModel):
    patient_name: str
    age: str
    gender: str
    diagnosis: str
    # --- UPDATED TO USE THE MEDICATION CLASS ---
    medications: List[Medication]
    instructions: List[str]
    warnings: List[str]
    follow_up: Optional[str]
    prescription_date: datetime
    doctor_name: str = "Medical AI Assistant"
    vitals_summary: Optional[str] = None

class MedicalResponse(BaseModel):
    response_text: str
    next_question: Optional[InteractiveQuestion] = None
    current_stage: str
    progress_percentage: float
    medical_assessment: Dict[str, Any]
    diagnosis: Optional[str] = None
    prescription: Optional[Prescription] = None
    conversation_ended: bool = Field(default=False)
    timestamp: datetime
    is_diagnosis_complete: bool = Field(default=False)
    vitals_data: Optional[VitalSigns] = None

class SystemInfo(BaseModel):
    model_config = {"protected_namespaces": ()}
    ai_model: str
    api_status: str
    is_model_loaded: bool
    vitals_connected: bool = False

class PrintPrescriptionRequest(BaseModel):
    session_id: str
    patient_name: Optional[str] = "Patient"

class VitalsAnalysis(BaseModel):
    """Analysis result from vitals processor"""
    heart_rate_status: str
    oxygen_status: str
    stress_assessment: str
    temperature_status: str
    overall_assessment: str
    warnings: List[str] = Field(default_factory=list)