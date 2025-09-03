from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field, validator
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class VitalSignsInput(BaseModel):
    """Enhanced vital signs model for comprehensive health assessment"""
    
    # Core vitals
    temperature: Optional[float] = Field(None, description="Body temperature in Fahrenheit")
    heart_rate: Optional[int] = Field(None, description="Heart rate in beats per minute")
    systolic_bp: Optional[int] = Field(None, description="Systolic blood pressure")
    diastolic_bp: Optional[int] = Field(None, description="Diastolic blood pressure")
    respiratory_rate: Optional[int] = Field(None, description="Breaths per minute")
    spo2: Optional[float] = Field(None, description="Blood oxygen saturation percentage")
    
    # Physical measurements
    height_in_inches: Optional[int] = Field(None, description="Total height in inches")
    weight: Optional[float] = Field(None, description="Weight in kilograms")
    
    # Manual entry flag
    manual_entry: bool = Field(True, description="Indicates manual entry vs smartwatch")
    
    @validator('temperature')
    def validate_temperature(cls, v):
        if v is not None and (v < 90.0 or v > 110.0):
            raise ValueError('Temperature must be between 90°F and 110°F')
        return v
    
    @validator('heart_rate')
    def validate_heart_rate(cls, v):
        if v is not None and (v < 30 or v > 220):
            raise ValueError('Heart rate must be between 30 and 220 BPM')
        return v
    
    @validator('spo2')
    def validate_spo2(cls, v):
        if v is not None and (v < 70.0 or v > 100.0):
            raise ValueError('SpO2 must be between 70% and 100%')
        return v

class VitalsQuestion(BaseModel):
    """Question model for vitals collection"""
    question_id: str
    question_text: str
    question_type: str  # "vitals_collection"
    input_fields: List[Dict[str, Any]]
    required_fields: List[str]
    age_specific: bool = False
    gender_specific: bool = False

class EnhancedVitalsProcessor:
    """Enhanced vitals processor with age/gender-specific analysis"""
    
    def __init__(self):
        self.age_ranges = {
            "infant": {"min_age": 0, "max_age": 1},
            "toddler": {"min_age": 1, "max_age": 3},
            "child": {"min_age": 3, "max_age": 12},
            "teen": {"min_age": 13, "max_age": 19},
            "adult": {"min_age": 20, "max_age": 64},
            "elderly": {"min_age": 65, "max_age": 120}
        }
        
        self.normal_ranges = self._load_comprehensive_ranges()
    
    def _load_comprehensive_ranges(self) -> Dict[str, Dict[str, Any]]:
        """Load comprehensive vital sign ranges by age and gender"""
        return {
            "heart_rate": {
                "infant": {"min": 100, "max": 160, "ideal": 130},
                "toddler": {"min": 90, "max": 140, "ideal": 115},
                "child": {"min": 80, "max": 120, "ideal": 100},
                "teen": {"min": 60, "max": 100, "ideal": 80},
                "adult": {"min": 60, "max": 100, "ideal": 72},
                "elderly": {"min": 60, "max": 100, "ideal": 75}
            },
            "blood_pressure": {
                "child": {"systolic": {"min": 80, "max": 110}, "diastolic": {"min": 50, "max": 70}},
                "teen": {"systolic": {"min": 90, "max": 120}, "diastolic": {"min": 60, "max": 80}},
                "adult": {"systolic": {"min": 90, "max": 120}, "diastolic": {"min": 60, "max": 80}},
                "elderly": {"systolic": {"min": 90, "max": 140}, "diastolic": {"min": 60, "max": 90}}
            },
            "respiratory_rate": {
                "infant": {"min": 30, "max": 60},
                "toddler": {"min": 24, "max": 40},
                "child": {"min": 18, "max": 30},
                "teen": {"min": 12, "max": 20},
                "adult": {"min": 12, "max": 20},
                "elderly": {"min": 12, "max": 20}
            },
            "spo2": { "all_ages": {"min": 95, "max": 100, "ideal": 98} },
            "temperature": {
                "normal": {"min": 97.0, "max": 99.0}, "low_fever": {"min": 99.1, "max": 100.4},
                "moderate_fever": {"min": 100.5, "max": 102.0}, "high_fever": {"min": 102.1, "max": 104.0},
                "critical_fever": {"min": 104.1, "max": 110.0}
            },
            "bmi": {
                "underweight": {"max": 18.5}, "normal": {"min": 18.5, "max": 24.9},
                "overweight": {"min": 25.0, "max": 29.9}, "obese": {"min": 30.0, "max": 50.0}
            }
        }
    
    def generate_vitals_question(self, age_group: str, gender: str) -> VitalsQuestion:
        """Generate age and gender-appropriate vitals collection question"""
        
        # Core vitals that appear for ALL age groups
        input_fields = [
            {
                "field_name": "temperature", "label": "Body Temperature (°F)", "type": "number",
                "placeholder": "98.6", "min": 90.0, "max": 110.0, "step": 0.1,
                "required": True, "help_text": "Normal: 97.0-99.0°F"
            },
            {
                "field_name": "heart_rate", "label": "Heart Rate (BPM)", "type": "number",
                "placeholder": "72", "min": 30, "max": 220,
                "required": True, "help_text": self._get_hr_help_text(age_group)
            },
            {
                "field_name": "spo2", "label": "Blood Oxygen (SpO2) %", "type": "number",
                "placeholder": "98", "min": 70.0, "max": 100.0, "step": 0.1,
                "required": False, "help_text": "Normal: 95-100% (if available)"
            },
            {
                "field_name": "systolic_bp", "label": "Blood Pressure - Systolic (Top Number)",
                "type": "number", "placeholder": "120", "min": 70, "max": 200, "required": False,
                "help_text": self._get_bp_help_text(age_group)
            },
            {
                "field_name": "diastolic_bp", "label": "Blood Pressure - Diastolic (Bottom Number)",
                "type": "number", "placeholder": "80", "min": 40, "max": 120, "required": False,
                "help_text": "Normal for adults: 60-80 mmHg (if known)"
            },
            {
                "field_name": "respiratory_rate", "label": "Breathing Rate (breaths per minute)",
                "type": "number", "placeholder": "16", "min": 5, "max": 80, "required": False,
                "help_text": self._get_rr_help_text(age_group)
            }
        ]
        
        # Add weight field ONLY for infants
        if age_group == "infant":
            input_fields.append({
                "field_name": "weight",
                "label": "Weight (kg)",
                "type": "number", "placeholder": "4",
                "min": 1, "max": 15, "required": False,
                "help_text": "Infant's weight in kilograms"
            })

        # Add Height and Weight fields for everyone ELSE (child, teen, adult, elderly)
        if age_group in ["child", "teen", "adult", "elderly"]:
            physical_fields = [
                {
                    "field_name": "height_in_inches", "label": "Height (in inches)",
                    "type": "number", "placeholder": "66", "min": 36, "max": 96,
                    "required": False, "help_text": "For BMI calculation"
                },
                {
                    "field_name": "weight", "label": "Weight (kg)",
                    "type": "number", "placeholder": "70", "min": 10, "max": 250,
                    "required": False, "help_text": "For BMI calculation"
                }
            ]
            input_fields.extend(physical_fields)

        required_fields = ["temperature", "heart_rate"]
        question_text = self._generate_question_text(age_group, gender)
        
        return VitalsQuestion(
            question_id=f"vitals_collection_{age_group}",
            question_text=question_text,
            question_type="vitals_collection",
            input_fields=input_fields,
            required_fields=required_fields,
            age_specific=True,
            gender_specific=False
        )

    def _generate_question_text(self, age_group: str, gender: str) -> str:
        age_text = {
            "infant": "for your baby", "toddler": "for your toddler",
            "child": "for your child", "teen": "Now I need to collect your vital signs",
            "adult": "Now I need to collect your vital signs", 
            "elderly": "Now I need to collect your vital signs"
        }
        base_text = age_text.get(age_group, "Now I need to collect vital signs")
        return f"{base_text} to provide an accurate assessment. Please fill in the measurements you have available. Temperature and heart rate are most important."
    
    def _get_hr_help_text(self, age_group: str) -> str:
        ranges = self.normal_ranges["heart_rate"]
        range_info = ranges.get(age_group, ranges["adult"])
        return f"Normal for age: {range_info['min']}-{range_info['max']} BPM"
    
    def _get_rr_help_text(self, age_group: str) -> str:
        ranges = self.normal_ranges["respiratory_rate"]
        range_info = ranges.get(age_group, ranges["adult"])
        return f"Normal for age: {range_info['min']}-{range_info['max']} breaths/min"

    def _get_bp_help_text(self, age_group: str) -> str:
        ranges = self.normal_ranges["blood_pressure"]
        range_info = ranges.get(age_group)
        if range_info:
            return f"Normal for age: {range_info['systolic']['min']}-{range_info['systolic']['max']} mmHg"
        return "Normal for adults: 90-120 mmHg (if known)"

    def assess_comprehensive_vitals(self, vitals: VitalSignsInput, age_group: str, gender: str) -> Dict[str, Any]:
        assessment = {
            "individual_assessments": [], "overall_status": "normal",
            "warnings": [], "critical_alerts": [],
            "recommendations": [], "bmi_assessment": None, "risk_factors": []
        }
        
        if vitals.temperature is not None:
            temp_assessment = self._assess_temperature(vitals.temperature)
            assessment["individual_assessments"].append({"vital": "Temperature", "value": f"{vitals.temperature}°F", "status": temp_assessment["status"], "level": temp_assessment["level"]})
            if temp_assessment["level"] in ["warning", "critical"]:
                assessment["warnings"].extend(temp_assessment.get("warnings", []))
                if temp_assessment["level"] == "critical":
                    assessment["critical_alerts"].extend(temp_assessment.get("critical_alerts", []))
        
        if vitals.heart_rate is not None:
            hr_assessment = self._assess_heart_rate(vitals.heart_rate, age_group)
            assessment["individual_assessments"].append({"vital": "Heart Rate", "value": f"{vitals.heart_rate} BPM", "status": hr_assessment["status"], "level": hr_assessment["level"]})
            if hr_assessment["level"] in ["warning", "critical"]:
                assessment["warnings"].extend(hr_assessment.get("warnings", []))
        
        if vitals.systolic_bp and vitals.diastolic_bp:
            bp_assessment = self._assess_blood_pressure(vitals.systolic_bp, vitals.diastolic_bp, age_group)
            assessment["individual_assessments"].append({"vital": "Blood Pressure", "value": f"{vitals.systolic_bp}/{vitals.diastolic_bp} mmHg", "status": bp_assessment["status"], "level": bp_assessment["level"]})
        
        if vitals.spo2 is not None:
            spo2_assessment = self._assess_spo2(vitals.spo2)
            assessment["individual_assessments"].append({"vital": "Blood Oxygen", "value": f"{vitals.spo2}%", "status": spo2_assessment["status"], "level": spo2_assessment["level"]})
            if spo2_assessment["level"] == "critical":
                assessment["critical_alerts"].extend(spo2_assessment.get("critical_alerts", []))
        
        if vitals.height_in_inches and vitals.weight:
            height_meters = vitals.height_in_inches * 0.0254
            weight_kg = vitals.weight 
            if height_meters > 0:
                bmi = weight_kg / (height_meters ** 2)
                bmi_assessment = self._assess_bmi(bmi, age_group)
                assessment["bmi_assessment"] = {"bmi": round(bmi, 1), "category": bmi_assessment["category"], "status": bmi_assessment["status"], "level": bmi_assessment["level"]}
        
        levels = [item["level"] for item in assessment["individual_assessments"]]
        if "critical" in levels: assessment["overall_status"] = "critical"
        elif "warning" in levels: assessment["overall_status"] = "warning"
        elif "caution" in levels: assessment["overall_status"] = "caution"
        else: assessment["overall_status"] = "normal"
        
        assessment["recommendations"] = self._generate_recommendations(vitals, assessment, age_group, gender)
        return assessment
    
    def _assess_temperature(self, temp: float) -> Dict[str, Any]:
        ranges = self.normal_ranges["temperature"]
        if temp <= ranges["normal"]["max"]: return {"status": f"{temp}°F (Normal)", "level": "normal"}
        elif temp <= ranges["low_fever"]["max"]: return {"status": f"{temp}°F (Low-grade fever)", "level": "caution", "warnings": ["Low-grade fever detected - monitor symptoms"]}
        elif temp <= ranges["moderate_fever"]["max"]: return {"status": f"{temp}°F (Moderate fever)", "level": "warning", "warnings": ["Moderate fever - rest and stay hydrated"]}
        elif temp <= ranges["high_fever"]["max"]: return {"status": f"{temp}°F (High fever)", "level": "warning", "warnings": ["High fever - consider medical evaluation if persists"]}
        else: return {"status": f"{temp}°F (Very high fever - seek immediate care)", "level": "critical", "critical_alerts": ["Very high fever detected - seek immediate medical attention"]}
    
    def _assess_heart_rate(self, hr: int, age_group: str) -> Dict[str, Any]:
        ranges = self.normal_ranges["heart_rate"]
        age_range = ranges.get(age_group, ranges["adult"])
        if hr < age_range["min"]:
            if hr < 50: return {"status": f"{hr} BPM (Low - concerning)", "level": "warning", "warnings": ["Heart rate is significantly low - monitor for dizziness or weakness"]}
            return {"status": f"{hr} BPM (Below normal)", "level": "caution"}
        elif hr > age_range["max"]:
            if hr > 120: return {"status": f"{hr} BPM (Elevated - concerning)", "level": "warning", "warnings": ["Heart rate is elevated - ensure adequate rest and hydration"]}
            return {"status": f"{hr} BPM (Above normal)", "level": "caution"}
        else: return {"status": f"{hr} BPM (Normal)", "level": "normal"}
    
    def _assess_blood_pressure(self, systolic: int, diastolic: int, age_group: str) -> Dict[str, Any]:
        ranges = self.normal_ranges["blood_pressure"]
        age_range = ranges.get(age_group, ranges["adult"])
        sys_range = age_range["systolic"]
        dias_range = age_range["diastolic"]
        if systolic > 140 or diastolic > 90: return {"status": f"{systolic}/{diastolic} mmHg (High)", "level": "warning"}
        elif systolic < sys_range["min"] or diastolic < dias_range["min"]: return {"status": f"{systolic}/{diastolic} mmHg (Low)", "level": "caution"}
        else: return {"status": f"{systolic}/{diastolic} mmHg (Normal)", "level": "normal"}
    
    def _assess_spo2(self, spo2: float) -> Dict[str, Any]:
        if spo2 >= 98: return {"status": f"{spo2}% (Excellent)", "level": "normal"}
        elif spo2 >= 95: return {"status": f"{spo2}% (Normal)", "level": "normal"}
        elif spo2 >= 90: return {"status": f"{spo2}% (Low - monitor closely)", "level": "warning"}
        else: return {"status": f"{spo2}% (Critically low - seek immediate care)", "level": "critical", "critical_alerts": ["Critically low blood oxygen - seek immediate medical attention"]}
    
    def _assess_bmi(self, bmi: float, age_group: str) -> Dict[str, Any]:
        ranges = self.normal_ranges["bmi"]
        if bmi < ranges["underweight"]["max"]: return {"category": "Underweight", "status": "Below normal weight", "level": "caution"}
        elif bmi <= ranges["normal"]["max"]: return {"category": "Normal", "status": "Healthy weight", "level": "normal"}
        elif bmi <= ranges["overweight"]["max"]: return {"category": "Overweight", "status": "Above normal weight", "level": "caution"}
        else: return {"category": "Obese", "status": "Significantly above normal weight", "level": "warning"}
    
    def _generate_recommendations(self, vitals: VitalSignsInput, assessment: Dict, age_group: str, gender: str) -> List[str]:
        recommendations = []
        if vitals.temperature and vitals.temperature > 100.4:
            recommendations.extend(["Stay hydrated with plenty of fluids", "Rest and avoid strenuous activities", "Monitor temperature regularly", "Consider fever-reducing medications if needed"])
        if vitals.heart_rate:
            if vitals.heart_rate > 100: recommendations.append("Monitor heart rate and ensure adequate rest")
            elif vitals.heart_rate < 60: recommendations.append("Monitor for symptoms like dizziness or weakness")
        if vitals.spo2 and vitals.spo2 < 95:
            recommendations.extend(["Ensure good ventilation in your environment", "Practice deep breathing exercises", "Avoid smoking and secondhand smoke"])
        return recommendations
    
    def create_vitals_summary(self, vitals: VitalSignsInput, assessment: Dict) -> str:
        summary_parts = []
        for item in assessment["individual_assessments"]:
            summary_parts.append(f"{item['vital']}: {item['status']}")
        if assessment.get("bmi_assessment"):
            bmi_data = assessment["bmi_assessment"]
            summary_parts.append(f"BMI: {bmi_data['bmi']} ({bmi_data['category']})")
        summary = " | ".join(summary_parts)
        if assessment["warnings"]: summary += f" | Alerts: {'; '.join(assessment['warnings'])}"
        if assessment["critical_alerts"]: summary += f" | CRITICAL: {'; '.join(assessment['critical_alerts'])}"
        return summary