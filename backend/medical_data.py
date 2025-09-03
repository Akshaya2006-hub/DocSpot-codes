from datetime import datetime
from typing import Dict, List, Any, Optional
import re

class MedicalDatabase:
    """Handles medical data, questions, and OTC prescriptions"""
    
    def __init__(self):
        self.otc_medications = self._load_otc_medications()
        self.form_options = self._load_form_options()
        self.symptom_questions = self._load_symptom_questions()
        self.follow_up_questions = self._load_follow_up_questions()
        self.vitals_questions = self._load_vitals_questions()
        self.symptom_keywords = self._load_symptom_keywords()
        self.comprehensive_vitals_analyzer = self._initialize_vitals_analyzer()

    def _initialize_vitals_analyzer(self) -> 'VitalsAnalyzer':
        """Initialize comprehensive vitals analyzer"""
        return VitalsAnalyzer()

    def _load_symptom_keywords(self) -> Dict[str, List[str]]:
        """Load symptom keywords for extraction"""
        return {
            "fever": ["fever", "hot", "burning up", "temperature", "chills", "feverish"],
            "headache": ["headache", "head pain", "head ache", "migraine", "head hurts"],
            "cough": ["cough", "coughing", "hack", "phlegm", "mucus"],
            "sore_throat": ["sore throat", "throat pain", "throat hurts", "scratchy throat"],
            "cold": ["cold", "runny nose", "stuffy nose", "congestion", "sneezing"],
            "stomach_pain": ["stomach pain", "belly pain", "abdominal pain", "tummy ache", "stomach ache"],
            "nausea": ["nausea", "nauseous", "queasy", "sick to stomach", "vomiting", "throw up"],
            "diarrhea": ["diarrhea", "loose stools", "watery stools", "upset stomach"],
            "body_aches": ["body aches", "muscle pain", "joint pain", "aches", "sore muscles"],
            "allergies": ["allergies", "allergic", "sneezing", "itchy eyes", "runny nose"]
        }

    def extract_symptoms(self, text: str) -> List[str]:
        """Extract symptoms from user text"""
        if not text:
            return []
        
        text_lower = text.lower()
        found_symptoms = []
        
        for symptom, keywords in self.symptom_keywords.items():
            for keyword in keywords:
                if keyword in text_lower:
                    if symptom not in found_symptoms:
                        found_symptoms.append(symptom)
                    break
        
        return found_symptoms

    def analyze_comprehensive_vitals(self, vitals_data: Dict[str, str]) -> Dict[str, Any]:
        """Analyze comprehensive vitals data"""
        return self.comprehensive_vitals_analyzer.analyze_vitals(vitals_data)

    def create_enhanced_prescription(self, patient_info: Dict, diagnosis: str) -> 'Prescription':
        """Create enhanced prescription with comprehensive vitals data"""
        from models import Prescription, Medication
        
        age_info = patient_info.get('age_range', {})
        age = age_info.get('label', 'Unknown') if isinstance(age_info, dict) else str(age_info)
        age_val = age_info.get('value', 'adult') if isinstance(age_info, dict) else 'adult'
        gender = patient_info.get('gender', 'Not specified')
        primary_symptom = patient_info.get('primary_symptom', 'general')
        
        # Determine if patient is child or adult for dosing
        is_child = age_val in ['infant', 'child', 'teen']
        
        medications = self._get_otc_medications_for_symptom(primary_symptom, patient_info, is_child)
        instructions = self._generate_care_instructions(primary_symptom, patient_info, is_child)
        warnings = self._generate_otc_warnings(primary_symptom, is_child)
        
        # Add enhanced vitals considerations
        if patient_info.get('comprehensive_vitals'):
            vitals_data = patient_info['comprehensive_vitals']
            assessment = vitals_data.get('assessment', {})
            
            # Add vitals-specific warnings
            if assessment.get('warnings'):
                warnings.extend([f"Vitals Alert: {warning}" for warning in assessment['warnings']])
            
            # Add vitals-specific instructions
            if assessment.get('recommendations'):
                instructions.extend(assessment['recommendations'][:3])  # Add top 3 recommendations
        
        # Convert medication dicts to Medication objects
        medication_objects = []
        for med in medications:
            medication_objects.append(Medication(**med))
        
        return Prescription(
            medications=medication_objects,
            instructions=instructions,
            warnings=warnings,
            follow_up="If symptoms worsen or persist beyond 7 days, consult a healthcare provider or pharmacist."
        )

    def _load_vitals_questions(self) -> Dict[str, Dict[str, Any]]:
        """Load vitals collection questions"""
        return {
            "vitals_collection": {
                "text": "Would you like to provide your vital signs for a more comprehensive assessment?",
                "type": "single_choice",
                "options": "yes_no_options",
                "category": "vitals"
            },
            "vitals_current_temp": {
                "text": "What is your current temperature?",
                "type": "single_choice",
                "options": [
                    {"value": "normal", "label": "Normal (98.6°F / 37°C)"},
                    {"value": "low_fever", "label": "Low fever (99-100°F / 37.2-37.8°C)"},
                    {"value": "moderate_fever", "label": "Moderate fever (100-102°F / 37.8-38.9°C)"},
                    {"value": "high_fever", "label": "High fever (102°F+ / 38.9°C+)"},
                    {"value": "unknown", "label": "Not measured"}
                ],
                "category": "vitals"
            },
            "vitals_heart_rate": {
                "text": "Do you know your current heart rate (pulse)?",
                "type": "single_choice",
                "options": [
                    {"value": "normal", "label": "Normal (60-100 bpm)"},
                    {"value": "slow", "label": "Slow (under 60 bpm)"},
                    {"value": "fast", "label": "Fast (over 100 bpm)"},
                    {"value": "irregular", "label": "Irregular rhythm"},
                    {"value": "unknown", "label": "Not measured"}
                ],
                "category": "vitals"
            },
            "vitals_blood_pressure": {
                "text": "Do you know your current blood pressure?",
                "type": "single_choice",
                "options": [
                    {"value": "normal", "label": "Normal (120/80 or lower)"},
                    {"value": "elevated", "label": "Elevated (120-129/80)"},
                    {"value": "high_stage1", "label": "High Stage 1 (130-139/80-89)"},
                    {"value": "high_stage2", "label": "High Stage 2 (140+/90+)"},
                    {"value": "low", "label": "Low (under 90/60)"},
                    {"value": "unknown", "label": "Not measured"}
                ],
                "category": "vitals"
            },
            "vitals_breathing": {
                "text": "How is your breathing?",
                "type": "single_choice",
                "options": [
                    {"value": "normal", "label": "Normal, comfortable"},
                    {"value": "slightly_difficult", "label": "Slightly difficult"},
                    {"value": "labored", "label": "Labored or heavy"},
                    {"value": "very_difficult", "label": "Very difficult"},
                    {"value": "chest_pain", "label": "Chest pain with breathing"}
                ],
                "category": "vitals"
            },
            "vitals_oxygen_saturation": {
                "text": "Do you have an oxygen saturation reading?",
                "type": "single_choice",
                "options": [
                    {"value": "normal", "label": "Normal (95% or above)"},
                    {"value": "low_normal", "label": "Low normal (90-94%)"},
                    {"value": "low", "label": "Low (below 90%)"},
                    {"value": "unknown", "label": "Not measured"}
                ],
                "category": "vitals"
            }
        }

    def _load_otc_medications(self) -> Dict[str, Dict[str, Any]]:
        """Load over-the-counter medications database"""
        return {
            "acetaminophen": {
                "brand_names": ["Tylenol", "Panadol", "Calpol"],
                "uses": ["pain", "fever", "headache"],
                "adult_dose": "500-1000mg every 4-6 hours",
                "child_dose": "10-15mg/kg every 4-6 hours",
                "max_daily_adult": "3000mg",
                "max_daily_child": "75mg/kg",
                "instructions": ["Take with food if stomach upset", "Do not exceed maximum daily dose"]
            },
            "ibuprofen": {
                "brand_names": ["Advil", "Motrin", "Nurofen"],
                "uses": ["pain", "fever", "inflammation", "headache"],
                "adult_dose": "200-400mg every 4-6 hours",
                "child_dose": "5-10mg/kg every 6-8 hours",
                "max_daily_adult": "1200mg",
                "max_daily_child": "40mg/kg",
                "instructions": ["Take with food", "Not suitable for stomach ulcers"]
            },
            "dextromethorphan": {
                "brand_names": ["Robitussin DM", "Delsym"],
                "uses": ["dry cough"],
                "adult_dose": "15-30mg every 4 hours",
                "child_dose": "Age 6-12: 7.5-15mg every 4 hours",
                "instructions": ["Do not use for productive cough", "Not for children under 6"]
            },
            "throat_lozenges": {
                "brand_names": ["Strepsils", "Tyrozets", "Halls"],
                "uses": ["sore throat", "cough"],
                "adult_dose": "1 lozenge every 2-3 hours",
                "child_dose": "Age 6+: 1 lozenge every 2-3 hours",
                "instructions": ["Allow to dissolve slowly", "Not for children under 6"]
            },
            "antacids": {
                "brand_names": ["Tums", "Gaviscon", "Mylanta"],
                "uses": ["heartburn", "indigestion", "stomach pain"],
                "adult_dose": "2-4 tablets as needed",
                "child_dose": "Consult pharmacist for appropriate dose",
                "instructions": ["Chew thoroughly", "Take 1 hour after meals"]
            },
            "oral_rehydration": {
                "brand_names": ["ORS", "Pedialyte", "Dioralyte"],
                "uses": ["dehydration", "diarrhea", "vomiting"],
                "adult_dose": "200-400ml every loose stool",
                "child_dose": "75ml/kg in first 4 hours",
                "instructions": ["Prepare fresh", "Continue normal feeding"]
            },
            "antihistamine": {
                "brand_names": ["Benadryl", "Claritin", "Cetirizine"],
                "uses": ["allergies", "runny nose", "sneezing"],
                "adult_dose": "10mg once daily",
                "child_dose": "Age 6+: 5-10mg once daily",
                "instructions": ["May cause drowsiness", "Take with water"]
            }
        }

    def _load_form_options(self) -> Dict[str, List[Dict[str, Any]]]:
        """Load form options for questions"""
        return {
            "age_ranges": [
                {"value": "infant", "label": "0-2 years (Infant)", "age": 1},
                {"value": "child", "label": "3-12 years (Child)", "age": 7},
                {"value": "teen", "label": "13-17 years (Teenager)", "age": 15},
                {"value": "young_adult", "label": "18-30 years (Young Adult)", "age": 25},
                {"value": "adult", "label": "31-50 years (Adult)", "age": 40},
                {"value": "middle_aged", "label": "51-65 years (Middle-aged)", "age": 58},
                {"value": "elderly", "label": "66+ years (Elderly)", "age": 70}
            ],
            "gender_options": [
                {"value": "male", "label": "Male"},
                {"value": "female", "label": "Female"},
                {"value": "other", "label": "Other"}
            ],
            "primary_symptoms": [
                {"value": "fever", "label": "Fever (high temperature)"},
                {"value": "cold", "label": "Cold symptoms (runny nose, congestion)"},
                {"value": "cough", "label": "Cough (dry or with phlegm)"},
                {"value": "headache", "label": "Headache"},
                {"value": "stomach_pain", "label": "Stomach pain/discomfort"},
                {"value": "sore_throat", "label": "Sore throat"},
                {"value": "body_aches", "label": "Body aches and pains"},
                {"value": "nausea", "label": "Nausea/vomiting"},
                {"value": "diarrhea", "label": "Diarrhea"},
                {"value": "allergies", "label": "Allergy symptoms"},
                {"value": "other", "label": "Other symptoms"}
            ],
            "duration_options": [
                {"value": "few_hours", "label": "A few hours"},
                {"value": "today", "label": "Started today"},
                {"value": "1_2_days", "label": "1-2 days"},
                {"value": "3_5_days", "label": "3-5 days"},
                {"value": "1_week", "label": "About a week"},
                {"value": "longer", "label": "More than a week"}
            ],
            "severity_scale": [
                {"value": 1, "label": "1 - Very mild"},
                {"value": 2, "label": "2 - Mild"},
                {"value": 3, "label": "3 - Moderate"},
                {"value": 4, "label": "4 - Quite bothersome"},
                {"value": 5, "label": "5 - Severe"}
            ],
            "yes_no_options": [
                {"value": "yes", "label": "Yes"},
                {"value": "no", "label": "No"}
            ],
            "fever_range": [
                {"value": "normal", "label": "Normal (98.6°F / 37°C)"},
                {"value": "low", "label": "Low fever (99-100°F / 37.2-37.8°C)"},
                {"value": "moderate", "label": "Moderate fever (100-102°F / 37.8-38.9°C)"},
                {"value": "high", "label": "High fever (102°F+ / 38.9°C+)"},
                {"value": "unknown", "label": "Haven't measured"}
            ]
        }

    def _load_symptom_questions(self) -> Dict[str, Dict[str, Any]]:
        """Load primary symptom question"""
        return {
            "primary_symptom": {
                "text": "What is your main symptom or concern today?",
                "type": "single_choice",
                "options": "primary_symptoms",
                "category": "symptoms"
            }
        }

    def _load_follow_up_questions(self) -> Dict[str, Dict[str, Any]]:
        """Load follow-up questions based on symptoms, age, and gender"""
        return {
            # Fever-related questions
            "fever_duration": {
                "text": "How long have you had the fever?",
                "type": "single_choice",
                "options": "duration_options",
                "applies_to": ["fever"],
                "category": "follow_up"
            },
            "fever_severity": {
                "text": "How high is your temperature?",
                "type": "single_choice", 
                "options": "fever_range",
                "applies_to": ["fever"],
                "category": "follow_up"
            },
            "fever_other_symptoms": {
                "text": "Are you experiencing any other symptoms with the fever?",
                "type": "multiple_choice",
                "options": [
                    {"value": "chills", "label": "Chills"},
                    {"value": "headache", "label": "Headache"},
                    {"value": "body_aches", "label": "Body aches"},
                    {"value": "fatigue", "label": "Fatigue"},
                    {"value": "none", "label": "None of the above"}
                ],
                "applies_to": ["fever"],
                "category": "follow_up"
            },
            
            # Cold symptoms questions
            "cold_symptoms": {
                "text": "Which cold symptoms are you experiencing?",
                "type": "multiple_choice",
                "options": [
                    {"value": "runny_nose", "label": "Runny nose"},
                    {"value": "stuffy_nose", "label": "Stuffy/blocked nose"},
                    {"value": "sneezing", "label": "Sneezing"},
                    {"value": "watery_eyes", "label": "Watery eyes"},
                    {"value": "mild_cough", "label": "Mild cough"}
                ],
                "applies_to": ["cold"],
                "category": "follow_up"
            },
            "cold_duration": {
                "text": "How long have you had these cold symptoms?",
                "type": "single_choice",
                "options": "duration_options",
                "applies_to": ["cold"],
                "category": "follow_up"
            },
            
            # Cough questions
            "cough_type": {
                "text": "What type of cough do you have?",
                "type": "single_choice",
                "options": [
                    {"value": "dry", "label": "Dry cough (no phlegm)"},
                    {"value": "productive", "label": "Productive cough (with phlegm)"},
                    {"value": "occasional", "label": "Occasional cough"}
                ],
                "applies_to": ["cough"],
                "category": "follow_up"
            },
            "cough_duration": {
                "text": "How long have you been coughing?",
                "type": "single_choice",
                "options": "duration_options",
                "applies_to": ["cough"],
                "category": "follow_up"
            },
            
            # Headache questions
            "headache_type": {
                "text": "How would you describe your headache?",
                "type": "single_choice",
                "options": [
                    {"value": "tension", "label": "Dull, aching pain"},
                    {"value": "throbbing", "label": "Throbbing/pulsing pain"},
                    {"value": "sharp", "label": "Sharp, stabbing pain"},
                    {"value": "pressure", "label": "Pressure/tight feeling"}
                ],
                "applies_to": ["headache"],
                "category": "follow_up"
            },
            "headache_severity": {
                "text": "How severe is your headache?",
                "type": "single_choice",
                "options": "severity_scale",
                "applies_to": ["headache"],
                "category": "follow_up"
            },
            
            # Stomach pain questions
            "stomach_location": {
                "text": "Where is your stomach pain located?",
                "type": "single_choice",
                "options": [
                    {"value": "upper", "label": "Upper abdomen"},
                    {"value": "lower", "label": "Lower abdomen"},
                    {"value": "all_over", "label": "All over abdomen"},
                    {"value": "specific_spot", "label": "One specific spot"}
                ],
                "applies_to": ["stomach_pain"],
                "category": "follow_up"
            },
            "stomach_severity": {
                "text": "How severe is your stomach pain?",
                "type": "single_choice",
                "options": "severity_scale",
                "applies_to": ["stomach_pain"],
                "category": "follow_up"
            },
            
            # Sore throat questions
            "throat_severity": {
                "text": "How severe is your sore throat?",
                "type": "single_choice",
                "options": "severity_scale",
                "applies_to": ["sore_throat"],
                "category": "follow_up"
            },
            "throat_symptoms": {
                "text": "What other throat symptoms do you have?",
                "type": "multiple_choice",
                "options": [
                    {"value": "swallowing_pain", "label": "Pain when swallowing"},
                    {"value": "scratchy", "label": "Scratchy feeling"},
                    {"value": "hoarse_voice", "label": "Hoarse voice"},
                    {"value": "none", "label": "None of the above"}
                ],
                "applies_to": ["sore_throat"],
                "category": "follow_up"
            },
            
            # General questions
            "duration_general": {
                "text": "How long have you been experiencing these symptoms?",
                "type": "single_choice",
                "options": "duration_options",
                "applies_to": ["body_aches", "nausea", "diarrhea", "allergies", "other"],
                "category": "follow_up"
            },
            "severity_general": {
                "text": "How would you rate the severity of your symptoms?",
                "type": "single_choice",
                "options": "severity_scale",
                "applies_to": ["body_aches", "nausea", "diarrhea", "allergies", "other"],
                "category": "follow_up"
            },
            
            # Age/gender specific questions
            "menstrual_related": {
                "text": "Could your symptoms be related to your menstrual cycle?",
                "type": "single_choice",
                "options": "yes_no_options",
                "applies_to": ["headache", "stomach_pain", "body_aches"],
                "gender_specific": "female",
                "age_range": ["teen", "young_adult", "adult", "middle_aged"],
                "category": "follow_up"
            },
            "activity_level": {
                "text": "Have you been able to continue your normal activities?",
                "type": "single_choice",
                "options": [
                    {"value": "normal", "label": "Yes, completely normal"},
                    {"value": "reduced", "label": "Somewhat reduced activity"},
                    {"value": "limited", "label": "Very limited activity"},
                    {"value": "bedridden", "label": "Unable to get out of bed"}
                ],
                "applies_to": ["fever", "headache", "body_aches", "stomach_pain"],
                "category": "follow_up"
            }
        }

    def get_question(self, question_id: str) -> Optional['InteractiveQuestion']:
        """Get basic question by ID"""
        from models import InteractiveQuestion
        
        # Check symptom questions first
        if question_id in self.symptom_questions:
            q_data = self.symptom_questions[question_id]
        # Check vitals questions
        elif question_id in self.vitals_questions:
            q_data = self.vitals_questions[question_id]
        else:
            # Basic demographics questions
            basic_questions = {
                "age_range": {
                    "text": "What is your age group?",
                    "type": "single_choice",
                    "options": "age_ranges",
                    "category": "demographics"
                },
                "gender": {
                    "text": "Please select your gender:",
                    "type": "single_choice",
                    "options": "gender_options",
                    "category": "demographics"
                }
            }
            if question_id not in basic_questions:
                return None
            q_data = basic_questions[question_id]
        
        # Get options
        options = []
        if q_data.get("options"):
            option_key = q_data["options"]
            if isinstance(option_key, str) and option_key in self.form_options:
                options = self.form_options[option_key]
            elif isinstance(q_data.get("options"), list):
                options = q_data["options"]
        
        return InteractiveQuestion(
            question_id=question_id,
            question_text=q_data["text"],
            question_type=q_data["type"],
            options=options,
            category=q_data.get("category", "general")
        )

    def get_primary_symptom_question(self) -> 'InteractiveQuestion':
        """Get the primary symptom selection question"""
        return self.get_question("primary_symptom")

    def get_follow_up_question(self, primary_symptom: str, age_range: Dict, gender: str, question_number: int) -> Optional['InteractiveQuestion']:
        """Get age and gender appropriate follow-up questions"""
        from models import InteractiveQuestion
        
        # Get age value for filtering
        age_val = age_range.get('value') if isinstance(age_range, dict) else age_range
        
        # Find applicable questions for this symptom
        applicable_questions = []
        for q_id, q_data in self.follow_up_questions.items():
            applies_to = q_data.get('applies_to', [])
            
            # Check if question applies to this symptom
            if primary_symptom in applies_to:
                # Check gender restrictions
                gender_specific = q_data.get('gender_specific')
                if gender_specific and gender != gender_specific:
                    continue
                
                # Check age restrictions
                age_ranges = q_data.get('age_range', [])
                if age_ranges and age_val not in age_ranges:
                    continue
                
                applicable_questions.append((q_id, q_data))
        
        # Return question based on question number
        if question_number <= len(applicable_questions):
            q_id, q_data = applicable_questions[question_number - 1]
            
            # Get options
            options = []
            if q_data.get("options"):
                option_key = q_data["options"]
                if isinstance(option_key, str) and option_key in self.form_options:
                    options = self.form_options[option_key]
                elif isinstance(q_data["options"], list):
                    options = q_data["options"]
            
            return InteractiveQuestion(
                question_id=q_id,
                question_text=q_data["text"],
                question_type=q_data["type"],
                options=options,
                category=q_data.get("category", "follow_up")
            )
        
        return None

    def get_vitals_question(self, question_id: str) -> Optional['InteractiveQuestion']:
        """Get vitals question by ID"""
        return self.get_question(question_id)

    def create_prescription(self, patient_info: Dict, diagnosis: str) -> 'Prescription':
        """Create OTC prescription based on patient info and diagnosis"""
        from models import Prescription, Medication
        
        age_info = patient_info.get('age_range', {})
        age = age_info.get('label', 'Unknown') if isinstance(age_info, dict) else str(age_info)
        age_val = age_info.get('value', 'adult') if isinstance(age_info, dict) else 'adult'
        gender = patient_info.get('gender', 'Not specified')
        primary_symptom = patient_info.get('primary_symptom', 'general')
        
        # Determine if patient is child or adult for dosing
        is_child = age_val in ['infant', 'child', 'teen']
        
        medications = self._get_otc_medications_for_symptom(primary_symptom, patient_info, is_child)
        instructions = self._generate_care_instructions(primary_symptom, patient_info, is_child)
        warnings = self._generate_otc_warnings(primary_symptom, is_child)
        
        # Convert medication dicts to Medication objects
        medication_objects = []
        for med in medications:
            medication_objects.append(Medication(**med))
        
        return Prescription(
            medications=medication_objects,
            instructions=instructions,
            warnings=warnings,
            follow_up="If symptoms worsen or persist beyond 7 days, consult a healthcare provider or pharmacist."
        )

    def _get_otc_medications_for_symptom(self, symptom: str, patient_info: Dict, is_child: bool) -> List[Dict[str, str]]:
        """Get appropriate OTC medications for symptom"""
        medications = []
        
        # Medication mapping based on primary symptom
        symptom_med_map = {
            "fever": ["acetaminophen", "ibuprofen"],
            "headache": ["acetaminophen", "ibuprofen"],
            "cold": ["antihistamine", "throat_lozenges"],
            "cough": ["dextromethorphan", "throat_lozenges"] if not is_child else ["throat_lozenges"],
            "sore_throat": ["throat_lozenges", "acetaminophen"],
            "stomach_pain": ["antacids"],
            "nausea": ["oral_rehydration"],
            "diarrhea": ["oral_rehydration"],
            "body_aches": ["acetaminophen", "ibuprofen"],
            "allergies": ["antihistamine"]
        }
        
        med_keys = symptom_med_map.get(symptom, ["acetaminophen"])
        
        for med_key in med_keys:
            if med_key in self.otc_medications:
                med_info = self.otc_medications[med_key]
                
                # Choose appropriate dose
                dose = med_info.get('child_dose' if is_child else 'adult_dose', med_info.get('adult_dose', 'As directed'))
                
                medications.append({
                    "medication": f"{med_info['brand_names'][0]} ({med_key.replace('_', ' ').title()})",
                    "dosage": dose,
                    "frequency": "As needed" if "as needed" not in dose.lower() else "Follow package directions",
                    "purpose": self._get_medication_purpose(med_key, symptom)
                })
        
        return medications

    def _get_medication_purpose(self, med_key: str, symptom: str) -> str:
        """Get medication purpose based on symptom"""
        purpose_map = {
            "acetaminophen": "Pain and fever relief",
            "ibuprofen": "Pain, fever, and inflammation relief",
            "dextromethorphan": "Cough suppressant",
            "throat_lozenges": "Sore throat relief",
            "antacids": "Stomach acid neutralization",
            "oral_rehydration": "Fluid and electrolyte replacement",
            "antihistamine": "Allergy symptom relief"
        }
        return purpose_map.get(med_key, "Symptom relief")

    def _generate_care_instructions(self, symptom: str, patient_info: Dict, is_child: bool) -> List[str]:
        """Generate care instructions based on symptom"""
        base_instructions = [
            "Get plenty of rest (8-10 hours of sleep)",
            "Stay well hydrated - drink plenty of fluids",
            "Take medications as directed on package"
        ]
        
        symptom_specific = {
            "fever": [
                "Use cool compresses for comfort",
                "Wear light, breathable clothing",
                "Monitor temperature regularly"
            ],
            "cold": [
                "Use saline nasal spray for congestion",
                "Breathe steam from hot shower",
                "Avoid smoking and secondhand smoke"
            ],
            "cough": [
                "Use humidifier or breathe steam",
                "Avoid irritants like smoke",
                "Try honey for throat soothing (not for infants under 1 year)"
            ],
            "headache": [
                "Apply cold or warm compress to head",
                "Avoid loud noises and bright lights",
                "Practice relaxation techniques"
            ],
            "sore_throat": [
                "Gargle with warm salt water",
                "Drink warm liquids like tea with honey",
                "Avoid irritants like alcohol and smoking"
            ],
            "stomach_pain": [
                "Eat bland foods (BRAT diet: bananas, rice, applesauce, toast)",
                "Avoid spicy, fatty, or acidic foods",
                "Small, frequent meals instead of large ones"
            ]
        }
        
        instructions = base_instructions + symptom_specific.get(symptom, [])
        
        if is_child:
            instructions.append("Always supervise medication administration in children")
            instructions.append("Consult pharmacist for appropriate pediatric dosing")
        
        return instructions

    def _generate_otc_warnings(self, symptom: str, is_child: bool) -> List[str]:
        """Generate warnings for OTC treatment"""
        general_warnings = [
            "Do not exceed recommended dosage on medication packaging",
            "Read all labels carefully before taking medications",
            "Consult pharmacist if you have questions about medications"
        ]
        
        if is_child:
            general_warnings.extend([
                "Never give adult medications to children without proper dosing",
                "Avoid aspirin in children under 16 due to Reye's syndrome risk",
                "Seek medical care if child's condition worsens"
            ])
        
        emergency_warnings = [
            "Seek immediate medical care if fever exceeds 104°F (40°C)",
            "Get emergency help for difficulty breathing or chest pain",
            "Consult healthcare provider if symptoms worsen or persist beyond 7 days"
        ]
        
        symptom_specific = {
            "headache": ["Seek immediate care for sudden severe headache with neck stiffness"],
            "stomach_pain": ["Get medical attention for severe abdominal pain or blood in stool"],
            "fever": ["Monitor for signs of dehydration"]
        }
        
        warnings = general_warnings + emergency_warnings + symptom_specific.get(symptom, [])
        return warnings


class VitalsAnalyzer:
    """Comprehensive vitals analysis system"""
    
    def __init__(self):
        self.vital_ranges = self._load_vital_ranges()
        self.risk_factors = self._load_risk_factors()
        
    def _load_vital_ranges(self) -> Dict[str, Dict[str, Any]]:
        """Load normal ranges for vital signs by age group"""
        return {
            "temperature": {
                "normal": {"min": 36.1, "max": 37.2, "unit": "°C"},
                "low_fever": {"min": 37.2, "max": 37.8, "unit": "°C"},
                "moderate_fever": {"min": 37.8, "max": 38.9, "unit": "°C"},
                "high_fever": {"min": 38.9, "max": 42.0, "unit": "°C"}
            },
            "heart_rate": {
                "infant": {"min": 100, "max": 160, "unit": "bpm"},
                "child": {"min": 90, "max": 120, "unit": "bpm"},
                "teen": {"min": 60, "max": 100, "unit": "bpm"},
                "adult": {"min": 60, "max": 100, "unit": "bpm"},
                "elderly": {"min": 60, "max": 100, "unit": "bpm"}
            },
            "blood_pressure": {
                "child": {"systolic": {"min": 80, "max": 110}, "diastolic": {"min": 50, "max": 70}},
                "teen": {"systolic": {"min": 90, "max": 120}, "diastolic": {"min": 60, "max": 80}},
                "adult": {"systolic": {"min": 90, "max": 120}, "diastolic": {"min": 60, "max": 80}},
                "elderly": {"systolic": {"min": 90, "max": 140}, "diastolic": {"min": 60, "max": 90}}
            },
            "oxygen_saturation": {
                "normal": {"min": 95, "max": 100, "unit": "%"},
                "low_normal": {"min": 90, "max": 94, "unit": "%"},
                "critical": {"min": 0, "max": 89, "unit": "%"}
            }
        }
        
    def _load_risk_factors(self) -> Dict[str, List[str]]:
        """Load risk factors for different vital sign abnormalities"""
        return {
            "high_fever": [
                "Risk of dehydration",
                "Potential for febrile seizures in children",
                "May indicate serious infection"
            ],
            "low_bp": [
                "Risk of dizziness and falls",
                "Possible dehydration",
                "May indicate shock"
            ],
            "high_bp": [
                "Risk of cardiovascular complications",
                "May indicate hypertensive crisis",
                "Requires medical evaluation"
            ],
            "fast_heart_rate": [
                "May indicate dehydration or infection",
                "Could suggest anxiety or stress",
                "Possible cardiac issues"
            ],
            "slow_heart_rate": [
                "May indicate medication effects",
                "Could suggest cardiac conduction issues",
                "Possible hypothermia"
            ],
            "low_oxygen": [
                "Risk of organ dysfunction",
                "May indicate respiratory issues",
                "Requires immediate medical attention"
            ]
        }

    def analyze_vitals(self, vitals_data: Dict[str, str]) -> Dict[str, Any]:
        """Comprehensive analysis of vital signs"""
        analysis = {
            "overall_status": "normal",
            "warnings": [],
            "recommendations": [],
            "risk_level": "low",
            "detailed_analysis": {}
        }
        
        # Analyze each vital sign
        for vital, value in vitals_data.items():
            if vital.startswith('vitals_') and value != 'unknown':
                vital_name = vital.replace('vitals_', '')
                vital_analysis = self._analyze_single_vital(vital_name, value)
                analysis["detailed_analysis"][vital_name] = vital_analysis
                
                # Update overall status based on individual vitals
                if vital_analysis["status"] == "abnormal":
                    analysis["overall_status"] = "abnormal"
                    analysis["warnings"].extend(vital_analysis["warnings"])
                    analysis["recommendations"].extend(vital_analysis["recommendations"])
                    
                    # Update risk level
                    if vital_analysis["risk_level"] == "high":
                        analysis["risk_level"] = "high"
                    elif vital_analysis["risk_level"] == "medium" and analysis["risk_level"] == "low":
                        analysis["risk_level"] = "medium"
        
        # Add comprehensive recommendations
        analysis["recommendations"].extend(self._get_comprehensive_recommendations(analysis))
        
        # Remove duplicates
        analysis["warnings"] = list(set(analysis["warnings"]))
        analysis["recommendations"] = list(set(analysis["recommendations"]))
        
        return analysis

    def _analyze_single_vital(self, vital_name: str, value: str) -> Dict[str, Any]:
        """Analyze individual vital sign"""
        analysis = {
            "value": value,
            "status": "normal",
            "warnings": [],
            "recommendations": [],
            "risk_level": "low"
        }
        
        # Temperature analysis
        if vital_name == "current_temp":
            if value == "high_fever":
                analysis["status"] = "abnormal"
                analysis["risk_level"] = "high"
                analysis["warnings"] = self.risk_factors["high_fever"]
                analysis["recommendations"] = [
                    "Monitor temperature closely",
                    "Ensure adequate fluid intake",
                    "Consider fever-reducing medication"
                ]
            elif value in ["moderate_fever", "low_fever"]:
                analysis["status"] = "abnormal"
                analysis["risk_level"] = "medium"
                analysis["recommendations"] = [
                    "Monitor temperature regularly",
                    "Stay hydrated",
                    "Rest and avoid strenuous activity"
                ]
        
        # Heart rate analysis
        elif vital_name == "heart_rate":
            if value == "fast":
                analysis["status"] = "abnormal"
                analysis["risk_level"] = "medium"
                analysis["warnings"] = self.risk_factors["fast_heart_rate"]
                analysis["recommendations"] = [
                    "Monitor heart rate",
                    "Stay calm and rest",
                    "Avoid caffeine and stimulants"
                ]
            elif value == "slow":
                analysis["status"] = "abnormal"
                analysis["risk_level"] = "medium"
                analysis["warnings"] = self.risk_factors["slow_heart_rate"]
                analysis["recommendations"] = [
                    "Monitor symptoms",
                    "Avoid sudden position changes"
                ]
            elif value == "irregular":
                analysis["status"] = "abnormal"
                analysis["risk_level"] = "high"
                analysis["warnings"] = ["Irregular heart rhythm may require medical evaluation"]
                analysis["recommendations"] = [
                    "Consider medical consultation",
                    "Monitor for additional symptoms"
                ]
        
        # Blood pressure analysis
        elif vital_name == "blood_pressure":
            if value in ["high_stage1", "high_stage2"]:
                analysis["status"] = "abnormal"
                analysis["risk_level"] = "high" if value == "high_stage2" else "medium"
                analysis["warnings"] = self.risk_factors["high_bp"]
                analysis["recommendations"] = [
                    "Monitor blood pressure regularly",
                    "Limit sodium intake",
                    "Engage in light physical activity if able"
                ]
            elif value == "low":
                analysis["status"] = "abnormal"
                analysis["risk_level"] = "medium"
                analysis["warnings"] = self.risk_factors["low_bp"]
                analysis["recommendations"] = [
                    "Stay hydrated",
                    "Avoid sudden position changes",
                    "Monitor for dizziness"
                ]
        
        # Breathing analysis
        elif vital_name == "breathing":
            if value in ["labored", "very_difficult", "chest_pain"]:
                analysis["status"] = "abnormal"
                analysis["risk_level"] = "high"
                analysis["warnings"] = ["Breathing difficulties require immediate attention"]
                analysis["recommendations"] = [
                    "Seek immediate medical care",
                    "Sit upright to ease breathing",
                    "Avoid physical exertion"
                ]
            elif value == "slightly_difficult":
                analysis["status"] = "abnormal"
                analysis["risk_level"] = "medium"
                analysis["recommendations"] = [
                    "Monitor breathing closely",
                    "Rest and avoid exertion",
                    "Consider using a humidifier"
                ]
        
        # Oxygen saturation analysis
        elif vital_name == "oxygen_saturation":
            if value == "low":
                analysis["status"] = "abnormal"
                analysis["risk_level"] = "high"
                analysis["warnings"] = self.risk_factors["low_oxygen"]
                analysis["recommendations"] = [
                    "Seek immediate medical attention",
                    "Ensure proper ventilation",
                    "Avoid physical exertion"
                ]
            elif value == "low_normal":
                analysis["status"] = "abnormal"
                analysis["risk_level"] = "medium"
                analysis["recommendations"] = [
                    "Monitor oxygen levels closely",
                    "Practice deep breathing exercises",
                    "Ensure good air circulation"
                ]
        
        return analysis

    def _get_comprehensive_recommendations(self, analysis: Dict[str, Any]) -> List[str]:
        """Get comprehensive recommendations based on overall analysis"""
        recommendations = []
        
        if analysis["risk_level"] == "high":
            recommendations.extend([
                "Consider seeking immediate medical attention",
                "Have someone stay with you to monitor symptoms",
                "Keep emergency contacts readily available"
            ])
        elif analysis["risk_level"] == "medium":
            recommendations.extend([
                "Monitor symptoms closely over the next few hours",
                "Contact healthcare provider if condition worsens",
                "Ensure you have access to medical care if needed"
            ])
        
        if analysis["overall_status"] == "abnormal":
            recommendations.extend([
                "Document vital signs and symptoms for healthcare provider",
                "Avoid strenuous activities until symptoms improve",
                "Maintain a comfortable environment"
            ])
        
        return recommendations