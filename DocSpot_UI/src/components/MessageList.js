// src/components/MessageList.js
import React, { useEffect, useRef, useState } from 'react';

const MessageList = ({
  messages,
  currentQuestion,
  onQuestionResponse,
  finalDiagnosis,
  finalPrescription,
  onPrint,
  isAwaitingResponse,
}) => {
  const bottomRef = useRef(null);

  // State for vitals form
  const [vitalsData, setVitalsData] = useState({});
  const [vitalsErrors, setVitalsErrors] = useState({});

  // Auto-scroll to the bottom. This is existing functionality.
  useEffect(() => {
    if (bottomRef.current) {
      bottomRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, currentQuestion, finalDiagnosis, isAwaitingResponse]);

  // Reset vitals data when question changes
  useEffect(() => {
    if (currentQuestion && currentQuestion.category === 'vital_signs') {
      setVitalsData({});
      setVitalsErrors({});
    }
  }, [currentQuestion]);

  // Helper to format text from backend without changing styles
  const formatDiagnosisText = (text) => {
    return text.split('\n').map((line, index) => (
      <span key={index}>
        {line}
        <br />
      </span>
    ));
  };

  // Handle vitals input changes
  const handleVitalsChange = (fieldName, value) => {
    console.log('🔧 VITALS INPUT CHANGE:', fieldName, '=', value);
    setVitalsData(prev => ({
      ...prev,
      [fieldName]: value
    }));

    // Clear error for this field when user starts typing
    if (vitalsErrors[fieldName]) {
      setVitalsErrors(prev => ({
        ...prev,
        [fieldName]: null
      }));
    }
  };

  // Validate vitals data
  const validateVitals = (data, requiredFields = []) => {
    const errors = {};

    // Check required fields
    requiredFields.forEach(field => {
      if (!data[field] || data[field].toString().trim() === '') {
        errors[field] = 'This field is required';
      }
    });

    // Validate specific ranges
    if (data.temperature) {
      const temp = parseFloat(data.temperature);
      if (isNaN(temp) || temp < 90 || temp > 110) {
        errors.temperature = 'Please enter a valid temperature (90-110°F)';
      }
    }

    if (data.heart_rate) {
      const hr = parseInt(data.heart_rate);
      if (isNaN(hr) || hr < 40 || hr > 200) {
        errors.heart_rate = 'Please enter a valid heart rate (40-200 bpm)';
      }
    }

    if (data.systolic_bp) {
      const sys = parseInt(data.systolic_bp);
      if (isNaN(sys) || sys < 70 || sys > 250) {
        errors.systolic_bp = 'Please enter a valid systolic pressure (70-250)';
      }
    }

    if (data.diastolic_bp) {
      const dia = parseInt(data.diastolic_bp);
      if (isNaN(dia) || dia < 40 || dia > 150) {
        errors.diastolic_bp = 'Please enter a valid diastolic pressure (40-150)';
      }
    }

    if (data.respiratory_rate) {
      const rr = parseInt(data.respiratory_rate);
      if (isNaN(rr) || rr < 8 || rr > 40) {
        errors.respiratory_rate = 'Please enter a valid respiratory rate (8-40)';
      }
    }

    if (data.oxygen_saturation) {
      const o2 = parseInt(data.oxygen_saturation);
      if (isNaN(o2) || o2 < 70 || o2 > 100) {
        errors.oxygen_saturation = 'Please enter a valid oxygen saturation (70-100%)';
      }
    }

    if (data.weight) {
      const weight = parseFloat(data.weight);
      if (isNaN(weight) || weight < 10 || weight > 500) {
        errors.weight = 'Please enter a valid weight (10-500 lbs)';
      }
    }

    if (data.height_feet) {
      const feet = parseInt(data.height_feet);
      if (isNaN(feet) || feet < 2 || feet > 8) {
        errors.height_feet = 'Please enter valid feet (2-8)';
      }
    }

    if (data.height_inches) {
      const inches = parseInt(data.height_inches);
      if (isNaN(inches) || inches < 0 || inches > 11) {
        errors.height_inches = 'Please enter valid inches (0-11)';
      }
    }

    return errors;
  };

  // Handle vitals form submission
  const handleVitalsSubmit = async () => {
    console.log('🚀 SUBMITTING VITALS:', vitalsData);
    const requiredFields = currentQuestion.required_fields || ['temperature', 'heart_rate'];
    const errors = validateVitals(vitalsData, requiredFields);

    if (Object.keys(errors).length > 0) {
      console.log('❌ VALIDATION ERRORS:', errors);
      setVitalsErrors(errors);
      return;
    }

    // Convert string values to appropriate types
    const processedData = {};
    Object.keys(vitalsData).forEach(key => {
      const value = vitalsData[key];
      if (value && value.toString().trim() !== '') {
        // Convert numeric fields to numbers
        if (['temperature', 'heart_rate', 'systolic_bp', 'diastolic_bp',
          'respiratory_rate', 'oxygen_saturation', 'weight',
          'height_feet', 'height_inches'].includes(key)) {
          processedData[key] = parseFloat(value);
        } else {
          processedData[key] = value;
        }
      }
    });

    console.log('✅ PROCESSED VITALS DATA:', processedData);
    // Send vitals data through the existing callback but mark it as vitals
    onQuestionResponse(currentQuestion.question_id, processedData, 'vitals');
  };

  // Render vitals input form
  const renderVitalsForm = (question) => {
    console.log('🏥 RENDERING VITALS FORM:', question);
    console.log('📋 Input fields:', question.input_fields);
    console.log('📋 Required fields:', question.required_fields);

    const inputFields = question.input_fields || [];

    if (inputFields.length === 0) {
      console.log('⚠️ NO INPUT FIELDS FOUND!');
      return (
        <div className="vitals-form">
          <div style={{ color: 'red', padding: '10px' }}>
            DEBUG: No input fields found in question object!
            <br />
            Question keys: {Object.keys(question).join(', ')}
          </div>
        </div>
      );
    }

    return (
      <div className="vitals-form">
        <div className="vitals-grid" style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))',
          gap: '15px',
          padding: '20px',
          backgroundColor: '#f8f9fa',
          borderRadius: '8px',
          margin: '10px 0'
        }}>
          {inputFields.map((field, index) => {
            console.log(`🔧 Rendering field ${index}:`, field);

            // Handle both field_name and name properties
            const fieldName = field.field_name || field.name;
            if (!fieldName) {
              console.error('❌ Field missing name/field_name:', field);
              return null;
            }

            return (
              <div key={fieldName} className="vitals-input-group" style={{
                display: 'flex',
                flexDirection: 'column',
                gap: '5px'
              }}>
                <label className="vitals-label" style={{
                  fontWeight: 'bold',
                  fontSize: '14px',
                  color: '#333'
                }}>
                  {field.label}
                  {question.required_fields?.includes(fieldName) &&
                    <span className="required" style={{ color: 'red' }}>*</span>
                  }
                </label>

                {field.type === 'select' ? (
                  <select
                    className={`vitals-select ${vitalsErrors[fieldName] ? 'error' : ''}`}
                    style={{
                      padding: '8px',
                      border: vitalsErrors[fieldName] ? '2px solid red' : '1px solid #ddd',
                      borderRadius: '4px',
                      fontSize: '14px'
                    }}
                    value={vitalsData[fieldName] || ''}
                    onChange={(e) => handleVitalsChange(fieldName, e.target.value)}
                  >
                    <option value="">Select...</option>
                    {field.options?.map((option, i) => (
                      <option key={i} value={option.value}>{option.label}</option>
                    ))}
                  </select>
                ) : (
                  <input
                    type={field.type || 'number'}
                    className={`vitals-input ${vitalsErrors[fieldName] ? 'error' : ''}`}
                    style={{
                      padding: '8px',
                      border: vitalsErrors[fieldName] ? '2px solid red' : '1px solid #ddd',
                      borderRadius: '4px',
                      fontSize: '14px'
                    }}
                    placeholder={field.placeholder}
                    value={vitalsData[fieldName] || ''}
                    onChange={(e) => handleVitalsChange(fieldName, e.target.value)}
                    min={field.min}
                    max={field.max}
                    step={field.step}
                  />
                )}

                {vitalsErrors[fieldName] && (
                  <span className="vitals-error" style={{
                    color: 'red',
                    fontSize: '12px'
                  }}>
                    {vitalsErrors[fieldName]}
                  </span>
                )}

                {field.unit && (
                  <span className="vitals-unit" style={{
                    fontSize: '12px',
                    color: '#666'
                  }}>
                    Unit: {field.unit}
                  </span>
                )}

                {field.help_text && (
                  <span className="vitals-help-text" style={{
                    fontSize: '11px',
                    color: '#888',
                    fontStyle: 'italic'
                  }}>
                    {field.help_text}
                  </span>
                )}
              </div>
            );
          })}
        </div>
        
        {/* --- ADDED THIS SECTION --- */}
        <div className="vitals-buttons" style={{ textAlign: 'center', marginTop: '20px' }}>
          <button
            className="vitals-submit-button"
            style={{
              backgroundColor: '#28a745',
              color: 'white',
              padding: '12px 24px',
              border: 'none',
              borderRadius: '5px',
              fontSize: '16px',
              cursor: 'pointer',
              opacity: isAwaitingResponse ? 0.6 : 1
            }}
            onClick={handleVitalsSubmit}
            disabled={isAwaitingResponse}
          >
            {isAwaitingResponse ? 'Submitting...' : 'Submit Vital Signs'}
          </button>
        </div>
        {/* --- END OF ADDED SECTION --- */}

        <div className="vitals-help" style={{
          textAlign: 'center',
          padding: '10px',
          backgroundColor: '#e8f5e8',
          borderRadius: '5px',
          fontSize: '13px',
          marginTop: '15px'
        }}>
          💡 Fill in the measurements you have available. At minimum, temperature and heart rate help significantly with diagnosis.
        </div>

        {/* Debug info (remove in production) */}
        <div style={{
          marginTop: '10px',
          padding: '10px',
          backgroundColor: '#f0f0f0',
          borderRadius: '5px',
          fontSize: '12px',
          fontFamily: 'monospace'
        }}>
          <strong>DEBUG INFO:</strong><br />
          Question ID: {question.question_id}<br />
          Category: {question.category}<br />
          Input Fields Count: {inputFields.length}<br />
          Current Data: {JSON.stringify(vitalsData, null, 2)}
        </div>
      </div>
    );
  };

  return (
    <div className="message-list">
      {/* Renders all past text messages using your existing CSS classes */}
      {messages.map((msg, index) => (
        <div
          key={index}
          className={`message ${msg.sender === 'user' ? 'user' : 'bot'}`}
        >
          {msg.text}
        </div>
      ))}

      {/* Renders the current question from the backend */}
      {currentQuestion && (
        <div className="message bot">
          <div className="question-text">{currentQuestion.question_text}</div>

          {/* Check if this is a vitals question */}
          {currentQuestion.category === 'vital_signs' ? (
            renderVitalsForm(currentQuestion)
          ) : (
            /* Renders regular option buttons using your existing CSS classes */
            <div className="bot-options-container">
              {currentQuestion.options?.map((option, i) => (
                <button
                  key={i}
                  className="option-button"
                  onClick={() => onQuestionResponse(currentQuestion.question_id, option.value)}
                >
                  {option.label}
                </button>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Renders the final report using your existing CSS classes */}
      {finalDiagnosis && (
        <div className="message bot final-report">
          {formatDiagnosisText(finalDiagnosis)}
          {finalPrescription && (
            <div className="prescription-summary">
              <h4>Treatment Plan:</h4>
              <ul style={{ paddingLeft: '20px', listStyleType: 'disc' }}>
                {finalPrescription.medications.map((med, i) => (
                  <li key={i}>
                    <strong>{med.medication}:</strong> {med.dosage} ({med.frequency})
                  </li>
                ))}
              </ul>
              {/* This button can be styled with your own CSS */}
              <button className="print-button" onClick={onPrint}>
                Print Full Prescription
              </button>
            </div>
          )}
        </div>
      )}

      {/* Renders the loading indicator using your existing CSS */}
      {isAwaitingResponse && <div className="typing-indicator">Dr. Medical AI is thinking...</div>}

      <div ref={bottomRef} />
    </div>
  );
};

export default MessageList;