import os
import uvicorn
import logging
import time
import httpx  # Use httpx for async requests
import base64
from datetime import datetime
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

# Import from separate modules
from models import MedicalQuery, MedicalResponse, InteractiveQuestion, PrintPrescriptionRequest
from medical_data import MedicalDatabase
from pdf_generator import PrescriptionPDFGenerator
# Add these imports for enhanced vitals
from vitals_collection import VitalSignsInput, VitalsQuestion, EnhancedVitalsProcessor

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# --- PERPLEXITY AI CONFIGURATION ---
PERPLEXITY_API_KEY = os.getenv("PERPLEXITY_API_KEY")
PERPLEXITY_API_URL = "https://api.perplexity.ai/chat/completions"

class PerplexityAI:
    """Asynchronous Perplexity AI client"""
    
    def __init__(self):
        self.api_key = PERPLEXITY_API_KEY
        self.api_url = PERPLEXITY_API_URL
        self.is_loaded = False
        self.loading_error = None
        
        # UPDATED: Using your new list of models
        self.MODELS = [
            "llama-3.3-sonar-small-128k-online",
            "llama-3.3-sonar-large-128k-online",
            "sonar-pro",
            "sonar",
            "claude-3-5-sonnet-20241022",
            "gpt-4o-mini"
        ]
        
        if not self.api_key:
            self.loading_error = "PERPLEXITY_API_KEY not found"

    async def test_connection(self):
        """Async connection test"""
        if not self.api_key: return
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        
        # UPDATED: Use a fast model from the new list for testing
        payload = {
            "model": "sonar",
            "messages": [{"role": "user", "content": "Hi"}],
            "max_tokens": 5
        }
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(self.api_url, headers=headers, json=payload, timeout=10)
            if response.status_code == 200:
                self.is_loaded = True
                logger.info("✅ Perplexity AI connected successfully using 'sonar' model.")
            else:
                self.loading_error = f"API test failed: {response.status_code} - {response.text}"
                logger.error(f"❌ {self.loading_error}")
        except Exception as e:
            self.loading_error = f"Connection error: {str(e)}"
            logger.error(f"❌ {self.loading_error}")

    async def generate_diagnosis(self, prompt: str) -> str:
        """Generate diagnosis asynchronously"""
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        
        # UPDATED: Use the best model from your list for diagnosis
        payload = {
            "model": "sonar-pro",
            "messages": [
                {"role": "system", "content": "You are a medical professional. Provide concise diagnosis and treatment recommendations in under 80 words."},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 120, "temperature": 0.1
        }
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(self.api_url, headers=headers, json=payload, timeout=15)
            if response.status_code == 200:
                data = response.json()
                return data['choices'][0]['message']['content'].strip()
            return self._fallback_diagnosis(prompt)
        except Exception as e:
            logger.error(f"Diagnosis generation failed: {e}")
            return self._fallback_diagnosis(prompt)

    def _fallback_diagnosis(self, prompt: str) -> str:
        prompt_lower = prompt.lower()
        if any(word in prompt_lower for word in ['fever', 'temperature', 'hot']):
            return "Likely viral syndrome with fever. Recommend rest, fluids, and fever reducers like acetaminophen."
        elif any(word in prompt_lower for word in ['headache', 'head pain']):
            return "Tension headache likely. Recommend over-the-counter pain relievers and rest."
        elif any(word in prompt_lower for word in ['cough', 'throat', 'sore']):
            return "Upper respiratory infection. Recommend throat lozenges and cough suppressants."
        elif any(word in prompt_lower for word in ['stomach', 'nausea', 'belly']):
            return "Gastric upset. Recommend bland diet, fluids, and antacids if needed."
        else:
            return "Based on symptoms, recommend symptomatic treatment and monitoring."

class MedicalAI:
    """Main Application Logic Controller with Enhanced Vitals"""
    
    def __init__(self):
        self.ai_client = PerplexityAI()
        self.medical_db = MedicalDatabase()
        self.pdf_generator = PrescriptionPDFGenerator()
        self.enhanced_vitals_processor = EnhancedVitalsProcessor()  # New enhanced processor
        self.active_sessions = {}
        self.question_sequence = ["age_range", "gender", "temperature", "symptom_duration", "pain_level", "allergies"]

    def _convert_vitals_question_to_interactive(self, vitals_question: VitalsQuestion) -> Dict[str, Any]:
        """Convert VitalsQuestion to InteractiveQuestion-compatible dict format - FIXED VERSION"""
        print(f"🔍 CONVERSION DEBUG: Converting VitalsQuestion with {len(vitals_question.input_fields)} input_fields")
        print(f"🔍 CONVERSION DEBUG: Question ID: {vitals_question.question_id}")
        print(f"🔍 CONVERSION DEBUG: Question Type: {vitals_question.question_type}")
        print(f"🔍 CONVERSION DEBUG: Required fields: {vitals_question.required_fields}")
        
        # Validate input_fields structure
        if not vitals_question.input_fields:
            print("❌ ERROR: VitalsQuestion has no input_fields!")
            raise ValueError("VitalsQuestion input_fields is empty")
        
        print(f"🔍 CONVERSION DEBUG: First field structure: {vitals_question.input_fields[0]}")
        
        # Convert VitalsQuestion to a dict that matches InteractiveQuestion structure
        result = {
            "question_id": vitals_question.question_id,
            "question_text": vitals_question.question_text,
            "question_type": vitals_question.question_type,
            "category": "vital_signs",  # Required by InteractiveQuestion
            "options": [],  # Empty for vitals collection (uses input_fields instead)
            "required": len(vitals_question.required_fields) > 0,
            "placeholder": "Fill in your vital signs measurements",
            "validation_rules": {},  # Could be enhanced later with field-specific rules
            "help_text": "Please provide accurate measurements for the best assessment",
            "conditional_logic": {},  # Not used for vitals collection
            "age_specific": vitals_question.age_specific,
            "gender_specific": vitals_question.gender_specific,
            
            # VitalsQuestion specific fields that frontend needs to process
            "input_fields": vitals_question.input_fields,
            "required_fields": vitals_question.required_fields,
            
            # Additional fields that might be expected by InteractiveQuestion
            "multiple_choice": False,
            "allows_other": False,
            "max_selections": None,
            "min_selections": None,
            "display_logic": {},
            "skip_conditions": {},
            
            # Metadata for frontend processing
            "is_vitals_collection": True,  # Flag to help frontend identify this as vitals
            "vitals_metadata": {
                "total_fields": len(vitals_question.input_fields),
                "required_count": len(vitals_question.required_fields),
                "field_types": [field.get("type", "unknown") for field in vitals_question.input_fields]
            }
        }
        
        print(f"🔍 CONVERSION DEBUG: Result created successfully")
        print(f"🔍 CONVERSION DEBUG: Result input_fields length: {len(result['input_fields'])}")
        print(f"🔍 CONVERSION DEBUG: Result required_fields: {result['required_fields']}")
        
        # Validate that all required InteractiveQuestion fields are present
        required_interactive_fields = [
            "question_id", "question_text", "question_type", "category", 
            "options", "required", "placeholder", "validation_rules", 
            "help_text", "conditional_logic"
        ]
        
        missing_fields = [field for field in required_interactive_fields if field not in result]
        if missing_fields:
            print(f"⚠️ CONVERSION WARNING: Missing InteractiveQuestion fields: {missing_fields}")
        else:
            print(f"✅ CONVERSION SUCCESS: All required InteractiveQuestion fields present")
        
        # Final validation
        if not result.get("input_fields"):
            print("❌ CRITICAL ERROR: Converted result has no input_fields!")
            raise ValueError("Conversion failed: no input_fields in result")
        
        print(f"🔍 CONVERSION DEBUG: Conversion completed successfully with {len(result['input_fields'])} input fields")
        return result

    async def process_consultation(self, query: MedicalQuery) -> MedicalResponse:
        """Enhanced process consultation with comprehensive vitals collection"""
        if not self.ai_client.is_loaded:
            return MedicalResponse(
                response_text=f"Medical AI unavailable: {self.ai_client.loading_error}", 
                current_stage="error", 
                progress_percentage=0.0, 
                medical_assessment={}, 
                timestamp=datetime.now()
            )

        session = self._get_or_create_session(query.session_id)
        logger.info(f"Processing consultation for session {query.session_id}")

        # Handle enhanced vitals data
        if query.vital_signs:
            # Process comprehensive vitals
            age_group = session['patient_info'].get('age_range', 'adult')
            gender = session['patient_info'].get('gender', 'unknown')
            
            # Convert age_range if it's a dict to string
            if isinstance(age_group, dict):
                age_group = age_group.get('value', 'adult')
            
            vitals_assessment = self.enhanced_vitals_processor.assess_comprehensive_vitals(
                query.vital_signs, age_group, gender
            )
            
            session['patient_info']['comprehensive_vitals'] = {
                'raw_vitals': query.vital_signs.dict(),
                'assessment': vitals_assessment,
                'summary': self.enhanced_vitals_processor.create_vitals_summary(
                    query.vital_signs, vitals_assessment
                )
            }
            
            logger.info(f"Enhanced vitals received and processed for {age_group} {gender}")
            
            # Check for critical vitals
            if vitals_assessment['overall_status'] == 'critical':
                return MedicalResponse(
                    response_text=f"""🚨 **CRITICAL VITALS DETECTED** 🚨

**Critical Alerts:**
{chr(10).join(['• ' + alert for alert in vitals_assessment['critical_alerts']])}

**Immediate Actions Required:**
• Seek emergency medical attention immediately
• Call 911 or go to the nearest emergency room
• Do not delay medical care

**Your Vitals Summary:**
{session['patient_info']['comprehensive_vitals']['summary']}

This assessment indicates potentially serious medical conditions that require immediate professional medical evaluation.""",
                    current_stage="emergency",
                    progress_percentage=10.0,
                    medical_assessment=session['patient_info'],
                    timestamp=datetime.now()
                )

        # Demographics phase leading to vitals collection
        if session.get('current_stage') != 'symptom_assessment':
            # Age collection
            if not session['patient_info'].get('age_range'):
                if 'age_range' in query.question_responses:
                    session['patient_info']['age_range'] = query.question_responses['age_range']
                    next_question = self.medical_db.get_question("gender")
                    return MedicalResponse(
                        response_text="Thank you. Now I need to know your gender for appropriate medical recommendations.",
                        next_question=next_question,
                        current_stage="demographics",
                        progress_percentage=20.0,
                        medical_assessment=session['patient_info'],
                        timestamp=datetime.now()
                    )
            
            # Gender collection - then move to vitals
            elif not session['patient_info'].get('gender'):
                if 'gender' in query.question_responses:
                    session['patient_info']['gender'] = query.question_responses['gender']
                    session['current_stage'] = 'vitals_collection'
                    
                    # Generate age and gender appropriate vitals question
                    age_group = session['patient_info']['age_range']
                    if isinstance(age_group, dict):
                        age_group = age_group.get('value', 'adult')
                    
                    gender = session['patient_info']['gender']
                    
                    try:
                        print(f"🔍 MAIN DEBUG: Generating vitals question for {age_group}, {gender}")
                        vitals_question = self.enhanced_vitals_processor.generate_vitals_question(age_group, gender)
                        print(f"🔍 MAIN DEBUG: VitalsQuestion generated successfully")
                        
                        # Convert VitalsQuestion to InteractiveQuestion format
                        interactive_vitals_question = self._convert_vitals_question_to_interactive(vitals_question)
                        print(f"🔍 MAIN DEBUG: Conversion completed successfully")
                        
                        return MedicalResponse(
                            response_text="Perfect! Now I need to collect your vital signs for an accurate medical assessment. Please fill in the measurements you have available - even basic measurements like temperature help significantly with diagnosis.",
                            next_question=interactive_vitals_question,
                            current_stage="vitals_collection",
                            progress_percentage=35.0,
                            medical_assessment=session['patient_info'],
                            timestamp=datetime.now()
                        )
                        
                    except Exception as e:
                        logger.error(f"Error generating vitals question: {str(e)}")
                        print(f"❌ ERROR in vitals question generation: {str(e)}")
                        # Fallback to regular symptom assessment
                        session['current_stage'] = 'symptom_assessment'
                        next_question = self.medical_db.get_primary_symptom_question()
                        return MedicalResponse(
                            response_text="Let's proceed with symptom assessment. What is your primary symptom?",
                            next_question=next_question,
                            current_stage="symptom_assessment",
                            progress_percentage=50.0,
                            medical_assessment=session['patient_info'],
                            timestamp=datetime.now()
                        )
            
            # Vitals collection phase
            elif session.get('current_stage') == 'vitals_collection':
                if query.vital_signs:
                    # Vitals already processed above, now move to symptoms
                    session['current_stage'] = 'symptom_assessment'
                    session['questions_asked'] = 0
                    
                    # Check if we can skip to diagnosis if vitals are very concerning
                    vitals_data = session['patient_info'].get('comprehensive_vitals', {})
                    assessment = vitals_data.get('assessment', {})
                    
                    if assessment.get('overall_status') in ['warning', 'critical']:
                        # Fast track to diagnosis if vitals are concerning
                        next_question = self.medical_db.get_primary_symptom_question()
                        return MedicalResponse(
                            response_text=f"""Thank you for providing your vital signs. 

**Your Vitals Assessment:**
{vitals_data.get('summary', 'Vitals processed')}

{self._format_vitals_warnings(assessment)}

Now, let's quickly identify your primary symptom to complete the assessment.""",
                            next_question=next_question,
                            current_stage="symptom_assessment",
                            progress_percentage=60.0,
                            medical_assessment=session['patient_info'],
                            timestamp=datetime.now()
                        )
                    else:
                        # Normal vitals, proceed with standard symptom assessment
                        next_question = self.medical_db.get_primary_symptom_question()
                        return MedicalResponse(
                            response_text="""Thank you for providing your vital signs. Your basic measurements look stable. 

Now let's assess your current symptoms to provide the most appropriate treatment recommendations.""",
                            next_question=next_question,
                            current_stage="symptom_assessment",
                            progress_percentage=50.0,
                            medical_assessment=session['patient_info'],
                            timestamp=datetime.now()
                        )
                else:
                    # Still waiting for vitals input - regenerate the question
                    age_group = session['patient_info']['age_range']
                    if isinstance(age_group, dict):
                        age_group = age_group.get('value', 'adult')
                    
                    gender = session['patient_info']['gender']
                    
                    try:
                        vitals_question = self.enhanced_vitals_processor.generate_vitals_question(age_group, gender)
                        interactive_vitals_question = self._convert_vitals_question_to_interactive(vitals_question)
                        
                        return MedicalResponse(
                            response_text="I'm still waiting for your vital signs. Please fill in at least the temperature and heart rate fields - these are essential for accurate diagnosis.",
                            next_question=interactive_vitals_question,
                            current_stage="vitals_collection",
                            progress_percentage=35.0,
                            medical_assessment=session['patient_info'],
                            timestamp=datetime.now()
                        )
                    except Exception as e:
                        logger.error(f"Error regenerating vitals question: {str(e)}")
                        # Move to symptom assessment as fallback
                        session['current_stage'] = 'symptom_assessment'
                        next_question = self.medical_db.get_primary_symptom_question()
                        return MedicalResponse(
                            response_text="Let's proceed with symptom assessment. What is your primary symptom?",
                            next_question=next_question,
                            current_stage="symptom_assessment",
                            progress_percentage=50.0,
                            medical_assessment=session['patient_info'],
                            timestamp=datetime.now()
                        )

        # Symptom assessment phase (reduced to 3 questions max since we have vitals)
        if session.get('current_stage') == 'symptom_assessment':
            questions_asked = session.get('questions_asked', 0)
            
            # Process symptom responses
            if query.question_responses:
                # Handle primary symptom selection
                if 'primary_symptom' in query.question_responses:
                    session['patient_info']['primary_symptom'] = query.question_responses['primary_symptom']
                    session['questions_asked'] = 1
                    
                    # With vitals data, we can be more targeted in follow-up questions
                    next_question = self.medical_db.get_follow_up_question(
                        session['patient_info']['primary_symptom'],
                        session['patient_info']['age_range'],
                        session['patient_info']['gender'],
                        1
                    )
                    
                    if next_question:
                        return MedicalResponse(
                            response_text=f"I understand you're experiencing {session['patient_info']['primary_symptom']}. Combined with your vital signs, I can provide a more accurate assessment. Let me ask one targeted question.",
                            next_question=next_question,
                            current_stage="symptom_assessment",
                            progress_percentage=70.0,
                            medical_assessment=session['patient_info'],
                            timestamp=datetime.now()
                        )
                
                # Handle follow-up responses
                else:
                    for key, value in query.question_responses.items():
                        session['patient_info'][key] = value
                    
                    questions_asked += 1
                    session['questions_asked'] = questions_asked
                    
                    # Reduced to max 3 questions since we have comprehensive vitals
                    if questions_asked < 3:
                        next_question = self.medical_db.get_follow_up_question(
                            session['patient_info']['primary_symptom'],
                            session['patient_info']['age_range'],
                            session['patient_info']['gender'],
                            questions_asked
                        )
                        
                        if next_question:
                            progress = 60.0 + (questions_asked / 3.0) * 30.0
                            return MedicalResponse(
                                response_text="Thank you. With your vitals and this information, I can provide a comprehensive assessment.",
                                next_question=next_question,
                                current_stage="symptom_assessment",
                                progress_percentage=progress,
                                medical_assessment=session['patient_info'],
                                timestamp=datetime.now()
                            )
                    
                    # Assessment complete - provide enhanced diagnosis
                    return await self._provide_enhanced_diagnosis(session)
            
            # If no responses yet, start with primary symptom question
            if questions_asked == 0:
                next_question = self.medical_db.get_primary_symptom_question()
                return MedicalResponse(
                    response_text="Now let's identify your primary symptom. With your vital signs data, I can provide a more targeted assessment.",
                    next_question=next_question,
                    current_stage="symptom_assessment",
                    progress_percentage=60.0,
                    medical_assessment=session['patient_info'],
                    timestamp=datetime.now()
                )

        # Handle initial symptom message (fallback to original logic if not in enhanced flow)
        if query.user_message and not session.get('initial_symptoms_processed', False):
            symptoms = self.medical_db.extract_symptoms(query.user_message)
            logger.info(f"Extracted symptoms: {symptoms}")
            if symptoms:
                session['patient_info']['symptoms'] = symptoms
                session['patient_info']['initial_complaint'] = query.user_message
                session['initial_symptoms_processed'] = True
                logger.info(f"Initial symptoms processed: {symptoms}")

        # Handle question responses (fallback)
        if query.question_responses:
            session['patient_info'].update(query.question_responses)
            # Count how many core questions have been answered
            answered_questions = [q for q in self.question_sequence if q in session['patient_info']]
            session['questions_asked'] = len(answered_questions)
            logger.info(f"Updated patient info: {session['patient_info']}")
            logger.info(f"Questions answered: {answered_questions}")

        # Additional symptom extraction from any new message
        if query.user_message:
            new_symptoms = self.medical_db.extract_symptoms(query.user_message)
            if new_symptoms:
                existing_symptoms = session['patient_info'].get('symptoms', [])
                combined_symptoms = list(set(existing_symptoms + new_symptoms))
                session['patient_info']['symptoms'] = combined_symptoms
                logger.info(f"Combined symptoms: {combined_symptoms}")

        questions_asked = session.get('questions_asked', 0)
        logger.info(f"Total questions asked: {questions_asked}")

        # Check if we can diagnose (either early diagnosis conditions met OR all questions answered)
        can_diagnose_early = self._can_diagnose_early(session)
        logger.info(f"Can diagnose early: {can_diagnose_early}")
        
        if (questions_asked >= 3 and can_diagnose_early) or questions_asked >= len(self.question_sequence):
            logger.info("Providing diagnosis...")
            return await self._provide_diagnosis(session, query.session_id)
        
        # Get next question
        next_question = self._get_next_question(session)
        logger.info(f"Next question: {next_question}")
        
        if next_question:
            response_text = self._get_response_text(questions_asked, session['patient_info'].get('symptoms', []))
            progress = (questions_asked / len(self.question_sequence)) * 85
            
            return MedicalResponse(
                response_text=response_text,
                next_question=next_question,
                current_stage="assessment",
                progress_percentage=progress,
                medical_assessment=session['patient_info'],
                timestamp=datetime.now()
            )
        
        # If no more questions, provide diagnosis
        logger.info("No more questions, providing diagnosis...")
        return await self._provide_diagnosis(session, query.session_id)

    def _format_vitals_warnings(self, assessment: Dict) -> str:
        """Format vitals warnings for display"""
        warning_text = ""
        
        if assessment.get('warnings'):
            warning_text += "⚠️ **Warnings:**\n"
            for warning in assessment['warnings']:
                warning_text += f"• {warning}\n"
        
        if assessment.get('critical_alerts'):
            warning_text += "🚨 **Critical Alerts:**\n"
            for alert in assessment['critical_alerts']:
                warning_text += f"• {alert}\n"
        
        if assessment.get('recommendations'):
            warning_text += "💡 **Recommendations:**\n"
            for rec in assessment['recommendations'][:3]:  # Limit to top 3
                warning_text += f"• {rec}\n"
        
        return warning_text

    async def _provide_enhanced_diagnosis(self, session: Dict) -> MedicalResponse:
        """Provide diagnosis using comprehensive vitals and symptoms"""
        logger.info("Generating enhanced diagnosis with comprehensive vitals...")
        
        # Create enhanced prompt with vitals assessment
        prompt = self._create_enhanced_diagnosis_prompt(session['patient_info'])
        diagnosis = await self.ai_client.generate_diagnosis(prompt)
        
        # Create prescription considering vitals data
        prescription = self.medical_db.create_enhanced_prescription(session['patient_info'], diagnosis)
        
        # Create comprehensive final response
        response_text = self._create_enhanced_final_response(session['patient_info'], diagnosis, prescription)
        
        # Update session with final results
        session.update({
            'stage': 'completed', 
            'diagnosis': diagnosis, 
            'prescription': prescription,
            'enhanced_assessment': True
        })
        
        return MedicalResponse(
            response_text=response_text, 
            current_stage="completed", 
            progress_percentage=100.0,
            medical_assessment=session['patient_info'], 
            diagnosis=diagnosis, 
            prescription=prescription,
            conversation_ended=True, 
            timestamp=datetime.now(), 
            is_diagnosis_complete=True
        )

    def _create_enhanced_diagnosis_prompt(self, info: Dict) -> str:
        """Create enhanced diagnosis prompt with comprehensive vitals"""
        parts = ["COMPREHENSIVE MEDICAL ASSESSMENT for OTC Treatment Recommendations:\n"]
        
        # Demographics
        if info.get('age_range'):
            age_val = info['age_range']
            age_label = age_val.get('label', str(age_val)) if isinstance(age_val, dict) else str(age_val)
            parts.append(f"**Patient Demographics:**")
            parts.append(f"• Age Group: {age_label}")
        
        if info.get('gender'):
            parts.append(f"• Gender: {info['gender']}")
        
        # Comprehensive Vitals Assessment
        if info.get('comprehensive_vitals'):
            vitals_data = info['comprehensive_vitals']
            parts.append(f"\n**VITAL SIGNS ASSESSMENT:**")
            parts.append(f"• Summary: {vitals_data.get('summary', 'Not available')}")
            
            # Detailed vitals breakdown
            assessment = vitals_data.get('assessment', {})
            if assessment.get('individual_assessments'):
                parts.append("• Individual Measurements:")
                for item in assessment['individual_assessments']:
                    parts.append(f"  - {item['vital']}: {item['status']}")
            
            # BMI if available
            if assessment.get('bmi_assessment'):
                bmi_data = assessment['bmi_assessment']
                parts.append(f"• BMI: {bmi_data['bmi']} ({bmi_data['category']} - {bmi_data['status']})")
            
            # Risk factors
            if assessment.get('warnings'):
                parts.append("• Clinical Concerns:")
                for warning in assessment['warnings']:
                    parts.append(f"  - {warning}")
        
        # Primary symptom and additional details
        if info.get('primary_symptom'):
            parts.append(f"\n**PRIMARY SYMPTOM:** {info['primary_symptom']}")
        
        # Additional symptom details
        symptom_details = []
        for key, value in info.items():
            if key not in ['age_range', 'gender', 'primary_symptom', 'comprehensive_vitals']:
                if isinstance(value, dict):
                    symptom_details.append(f"• {key}: {value.get('label', value)}")
                else:
                    symptom_details.append(f"• {key}: {value}")
        
        if symptom_details:
            parts.append("\n**ADDITIONAL SYMPTOM INFORMATION:**")
            parts.extend(symptom_details)
        
        parts.append("""
**INSTRUCTIONS FOR AI DIAGNOSIS:**
1. Analyze the comprehensive vital signs data as primary clinical indicators
2. Consider age and gender-specific normal ranges and risk factors
3. Correlate vital signs abnormalities with reported symptoms
4. Provide differential diagnosis in bullet points
5. Recommend ONLY over-the-counter medications appropriate for age group
6. Include specific warnings if vitals indicate concerning patterns
7. Consider BMI and other health indicators in treatment recommendations
8. Prioritize safety - recommend medical evaluation if vitals are concerning""")
        
        return '\n'.join(parts)

    def _create_enhanced_final_response(self, patient_info: Dict, diagnosis: str, prescription) -> str:
        """Create comprehensive final consultation response"""
        parts = [
            "## 🏥 COMPREHENSIVE MEDICAL CONSULTATION COMPLETED\n"
        ]
        
        # Vitals Summary Section
        if patient_info.get('comprehensive_vitals'):
            vitals_data = patient_info['comprehensive_vitals']
            assessment = vitals_data.get('assessment', {})
            
            parts.append("### 📊 VITAL SIGNS SUMMARY:")
            parts.append(f"**Overall Status:** {assessment.get('overall_status', 'Unknown').title()}")
            parts.append(f"**Measurements:** {vitals_data.get('summary', 'Not available')}")
            
            # BMI information
            if assessment.get('bmi_assessment'):
                bmi_data = assessment['bmi_assessment']
                parts.append(f"**BMI:** {bmi_data['bmi']} - {bmi_data['category']} ({bmi_data['status']})")
            
            parts.append("")
        
        # Diagnosis section
        parts.extend([
            "### 📋 MEDICAL DIAGNOSIS:",
            diagnosis,
            "\n### 💊 RECOMMENDED OTC MEDICATIONS:"
        ])
        
        for i, med in enumerate(prescription.medications, 1):
            parts.append(f"**{i}. {med['medication']}**")
            parts.append(f"   • Dosage: {med['dosage']}")
            parts.append(f"   • How to take: {med['frequency']}")
            parts.append(f"   • Purpose: {med['purpose']}\n")
        
        parts.append("### 🔄 CARE INSTRUCTIONS:")
        for inst in prescription.instructions:
            parts.append(f"• {inst}")
        
        # Enhanced warnings section with vitals considerations
        parts.append("\n### ⚠️ IMPORTANT WARNINGS & MONITORING:")
        for warning in prescription.warnings:
            parts.append(f"• {warning}")
        
        # Add vitals-specific monitoring if needed
        if patient_info.get('comprehensive_vitals'):
            assessment = patient_info['comprehensive_vitals'].get('assessment', {})
            if assessment.get('recommendations'):
                parts.append("\n### 📈 VITAL SIGNS MONITORING:")
                for rec in assessment['recommendations']:
                    parts.append(f"• {rec}")
        
        parts.append(f"\n### 📅 FOLLOW-UP: {prescription.follow_up}")
        
        # Enhanced emergency section
        parts.extend([
            "\n### 🚨 SEEK IMMEDIATE MEDICAL CARE IF:",
            "• Temperature rises above 104°F (40°C)",
            "• Heart rate becomes irregular or extremely fast/slow",
            "• Blood oxygen drops below 90% (if measurable)",
            "• Severe difficulty breathing or chest pain",
            "• Symptoms worsen rapidly or new concerning symptoms develop",
            "• Any severe reactions to recommended medications"
        ])
        
        parts.append("\n*✅ Comprehensive consultation completed. You can print your prescription below.*")
        
        return '\n'.join(parts)

    async def _provide_diagnosis(self, session: Dict, session_id: str) -> MedicalResponse:
        """Provide final diagnosis and prescription"""
        logger.info("Generating diagnosis...")
        prompt = self._create_diagnosis_prompt(session['patient_info'])
        diagnosis = await self.ai_client.generate_diagnosis(prompt)
        prescription = self.medical_db.create_prescription(session['patient_info'], diagnosis)
        response_text = self._create_final_response(diagnosis, prescription)
        
        # Update session with final results
        session.update({
            'stage': 'completed', 
            'diagnosis': diagnosis, 
            'prescription': prescription
        })
        
        return MedicalResponse(
            response_text=response_text, 
            current_stage="completed", 
            progress_percentage=100.0,
            medical_assessment=session['patient_info'], 
            diagnosis=diagnosis, 
            prescription=prescription,
            conversation_ended=True, 
            timestamp=datetime.now(), 
            is_diagnosis_complete=True
        )

    def _get_or_create_session(self, session_id: str) -> Dict:
        """Get or create session with proper initialization"""
        if session_id not in self.active_sessions:
            self.active_sessions[session_id] = {
                'patient_info': {}, 
                'questions_asked': 0, 
                'stage': 'assessment',
                'current_stage': 'demographics',  # Added for enhanced flow
                'initial_symptoms_processed': False
            }
            logger.info(f"Created new session: {session_id}")
        return self.active_sessions[session_id]

    def _can_diagnose_early(self, session: Dict) -> bool:
        """Check if we have enough info for early diagnosis"""
        info = session['patient_info']
        
        # Must have symptoms and basic demographics
        if not info.get('symptoms') or not info.get('age_range'):
            return False
        
        symptoms = info.get('symptoms', [])
        
        # Check for common conditions that can be diagnosed with fewer questions
        symptom_text = ' '.join(symptoms).lower()
        
        common_patterns = [
            'fever', 'headache', 'cough', 'sore throat', 
            'stomach pain', 'nausea', 'diarrhea', 'cold'
        ]
        
        has_common_condition = any(pattern in symptom_text for pattern in common_patterns)
        
        logger.info(f"Early diagnosis check - symptoms: {symptoms}, has_common: {has_common_condition}")
        
        return has_common_condition

    def _get_next_question(self, session: Dict) -> Optional[InteractiveQuestion]:
        """Get the next unanswered question"""
        for q_id in self.question_sequence:
            if q_id not in session['patient_info']:
                logger.info(f"Getting question: {q_id}")
                return self.medical_db.get_question(q_id)
        return None

    def _get_response_text(self, questions_asked: int, symptoms: List[str]) -> str:
        """Generate appropriate response text based on progress"""
        if questions_asked == 0 and symptoms:
            return f"I understand you're experiencing: {', '.join(symptoms)}. Let me gather some additional information to provide the best assessment."
        
        responses = [
            "I'll help assess your symptoms with a few questions.",
            "Thank you. Let me gather more clinical information.", 
            "Good, I need to check a few more details.", 
            "Excellent. Just a few more questions for a complete assessment.", 
            "Almost done collecting the information I need.", 
            "Final question to ensure safe treatment recommendations."
        ]
        return responses[min(questions_asked, len(responses) - 1)]

    def _create_diagnosis_prompt(self, info: Dict) -> str:
        """Create diagnosis prompt from patient information"""
        parts = ["MEDICAL CONSULTATION for OTC Treatment Recommendations:\n"]
        
        if info.get('age_range'):
            age_val = info['age_range']
            age_label = age_val.get('label', str(age_val)) if isinstance(age_val, dict) else str(age_val)
            parts.append(f"Patient Age: {age_label}")
        
        if info.get('gender'):
            parts.append(f"Gender: {info['gender']}")
        
        if info.get('symptoms'):
            parts.append(f"Symptoms: {', '.join(info['symptoms'])}")
        
        if info.get('temperature'):
            temp_val = info['temperature']
            temp_label = temp_val.get('label', str(temp_val)) if isinstance(temp_val, dict) else str(temp_val)
            parts.append(f"Temperature: {temp_label}")
        
        if info.get('symptom_duration'):
            duration_val = info['symptom_duration']
            duration_label = duration_val.get('label', str(duration_val)) if isinstance(duration_val, dict) else str(duration_val)
            parts.append(f"Duration: {duration_label}")
        
        if info.get('pain_level'):
            pain_val = info['pain_level']
            pain_label = pain_val.get('label', str(pain_val)) if isinstance(pain_val, dict) else str(pain_val)
            parts.append(f"Pain Level: {pain_label}")
        
        if info.get('allergies'):
            allergy_val = info['allergies']
            allergy_label = allergy_val.get('label', str(allergy_val)) if isinstance(allergy_val, dict) else str(allergy_val)
            parts.append(f"Allergies: {allergy_label}")
        
        parts.append("\nProvide diagnosis and recommend ONLY over-the-counter medications suitable for this age group.")
        
        return '\n'.join(parts)

    def _create_final_response(self, diagnosis: str, prescription) -> str:
        """Create final consultation response"""
        parts = [
            "## 🏥 MEDICAL CONSULTATION COMPLETED\n",
            "### 📋 DIAGNOSIS:",
            diagnosis,
            "\n### 💊 RECOMMENDED MEDICATIONS:"
        ]
        
        for i, med in enumerate(prescription.medications, 1):
            parts.append(f"**{i}. {med['medication']}**")
            parts.append(f"   • Dosage: {med['dosage']}")
            parts.append(f"   • How to take: {med['frequency']}")
            parts.append(f"   • Purpose: {med['purpose']}\n")
        
        parts.append("### 📝 INSTRUCTIONS:")
        for inst in prescription.instructions:
            parts.append(f"• {inst}")
        
        parts.append("\n### ⚠️ WARNINGS:")
        for warning in prescription.warnings:
            parts.append(f"• {warning}")
        
        parts.append(f"\n### 📅 FOLLOW-UP: {prescription.follow_up}")
        
        parts.append("\n*✅ Consultation completed. You can print your prescription below.*")
        
        return '\n'.join(parts)


# Global instance
medical_ai = MedicalAI()

# Lifespan event handler
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle startup and shutdown events"""
    logger.info("🚀 Starting Medical AI Backend...")
    
    # Test Perplexity connection on startup
    await medical_ai.ai_client.test_connection()
    
    if medical_ai.ai_client.is_loaded:
        logger.info("✅ All services initialized successfully")
    else:
        logger.warning(f"⚠️ Starting with limited functionality: {medical_ai.ai_client.loading_error}")
    
    yield
    
    logger.info("🛑 Shutting down Medical AI Backend...")

# FastAPI app with lifespan
app = FastAPI(
    title="Enhanced Medical AI Backend",
    description="Advanced Medical consultation API with comprehensive vitals assessment",
    version="2.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- API ENDPOINTS ---

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "running", 
        "service": "Enhanced Medical AI Backend",
        "version": "2.0.0",
        "ai_status": "connected" if medical_ai.ai_client.is_loaded else "limited",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/health")
async def health_check():
    """Health check endpoint for frontend"""
    return {
        "status": "healthy",
        "model_loaded": medical_ai.ai_client.is_loaded,  # Frontend expects this
        "services": {
            "perplexity_ai": "connected" if medical_ai.ai_client.is_loaded else f"error: {medical_ai.ai_client.loading_error}",
            "medical_db": "active",
            "pdf_generator": "active",
            "vitals_processor": "active"
        },
        "timestamp": datetime.now().isoformat()
    }

@app.post("/medical-consultation", response_model=MedicalResponse)
async def medical_consultation(query: MedicalQuery):
    """Medical consultation endpoint (frontend expects this path)"""
    try:
        logger.info(f"Received consultation request for session: {query.session_id}")
        
        if query.vital_signs:
            logger.info("Enhanced vitals data received")
        
        response = await medical_ai.process_consultation(query)
        logger.info(f"Consultation processed successfully for session: {query.session_id}")
        
        return response
    
    except Exception as e:
        logger.error(f"Consultation error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Consultation processing failed: {str(e)}")

@app.post("/consultation", response_model=MedicalResponse)
async def consultation_alias(query: MedicalQuery):
    """Main consultation endpoint with enhanced vitals support"""
    try:
        logger.info(f"Received consultation request for session: {query.session_id}")
        
        if query.vital_signs:
            logger.info("Enhanced vitals data received")
        
        response = await medical_ai.process_consultation(query)
        logger.info(f"Consultation processed successfully for session: {query.session_id}")
        
        return response
    
    except Exception as e:
        logger.error(f"Consultation error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Consultation processing failed: {str(e)}")

@app.post("/print-prescription")
async def print_prescription(request: PrintPrescriptionRequest):
    """Generate and return prescription PDF"""
    try:
        session = medical_ai.active_sessions.get(request.session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        if not session.get('prescription'):
            raise HTTPException(status_code=400, detail="No prescription available for this session")
        
        # Generate PDF
        pdf_bytes = medical_ai.pdf_generator.generate_prescription_pdf(
            session['patient_info'],
            session['diagnosis'],
            session['prescription']
        )
        
        # Convert to base64 for JSON response
        pdf_base64 = base64.b64encode(pdf_bytes).decode('utf-8')
        
        return {
            "pdf_data": pdf_base64,
            "filename": f"prescription_{request.session_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        }
    
    except Exception as e:
        logger.error(f"PDF generation error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {str(e)}")

@app.get("/sessions/{session_id}")
async def get_session_info(session_id: str):
    """Get session information"""
    session = medical_ai.active_sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return {
        "session_id": session_id,
        "stage": session.get('stage', 'active'),
        "questions_asked": session.get('questions_asked', 0),
        "has_diagnosis": 'diagnosis' in session,
        "has_prescription": 'prescription' in session,
        "enhanced_assessment": session.get('enhanced_assessment', False),
        "patient_info_keys": list(session.get('patient_info', {}).keys())
    }

@app.delete("/sessions/{session_id}")
async def clear_session(session_id: str):
    """Clear a session"""
    if session_id in medical_ai.active_sessions:
        del medical_ai.active_sessions[session_id]
        return {"message": f"Session {session_id} cleared successfully"}
    else:
        raise HTTPException(status_code=404, detail="Session not found")

@app.get("/models")
async def get_available_models():
    """Get list of available AI models"""
    return {
        "available_models": medical_ai.ai_client.MODELS,
        "current_status": "connected" if medical_ai.ai_client.is_loaded else "disconnected"
    }

# --- RUN SERVER ---
if __name__ == "__main__":
    import sys
    
    # Check if we're in the right directory
    required_files = ["models.py", "medical_data.py", "pdf_generator.py", "vitals_collection.py"]
    missing_files = [f for f in required_files if not os.path.exists(f)]
    
    if missing_files:
        logger.error(f"❌ Missing required files: {missing_files}")
        logger.error("Please ensure you're running from the correct directory with all required modules.")
        sys.exit(1)
    
    logger.info("🚀 Starting Enhanced Medical AI Backend...")
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )