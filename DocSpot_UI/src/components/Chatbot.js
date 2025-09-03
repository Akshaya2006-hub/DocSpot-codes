// src/components/Chatbot.js
import React, { useState, useRef, useEffect } from 'react';
import MessageList from './MessageList';
import ChatInput from './ChatInput';
import VideoPlayer from './VideoPlayer';
import '../App.css';

// Define the backend API URL
const API_URL = "http://localhost:8000";

const Chatbot = () => {
  // --- STATE MANAGEMENT ---
  const [messages, setMessages] = useState([]);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [apiStatus, setApiStatus] = useState("connecting");
  const [isAwaitingResponse, setIsAwaitingResponse] = useState(false);
  
  // New state for structured conversation
  const [sessionId, setSessionId] = useState(null);
  const [currentQuestion, setCurrentQuestion] = useState(null);
  const [finalDiagnosis, setFinalDiagnosis] = useState(null);
  const [finalPrescription, setFinalPrescription] = useState(null);

  const videoControlRef = useRef(null);

  // --- INITIALIZATION ---
  useEffect(() => {
    setSessionId(`session_${Date.now()}`);

    const checkApiHealth = async () => {
      try {
        const response = await fetch(`${API_URL}/health`);
        if (!response.ok) throw new Error("API not responding");
        
        const data = await response.json();
        if (data.model_loaded) {
          setApiStatus("online");
          const initialMessage = "Hello! I am your personal medical AI. To begin, please type 'Hi' or 'Hello'.";
          setMessages([{ text: initialMessage, sender: 'bot' }]);
          speak(initialMessage);
        } else {
          throw new Error("AI model failed to load on the backend.");
        }
      } catch (error) {
        setApiStatus("offline");
        const errorMessage = `Connection Error: ${error.message}. Please ensure the backend server is running.`;
        setMessages([{ text: errorMessage, sender: 'bot' }]);
        speak(errorMessage);
      }
    };

    checkApiHealth();
  }, []);

  // Add debug effect for currentQuestion changes
  useEffect(() => {
    console.log("🔍 FRONTEND DEBUG: currentQuestion updated:", currentQuestion);
    if (currentQuestion) {
      console.log("🔍 FRONTEND DEBUG: Question type:", currentQuestion.question_type);
      console.log("🔍 FRONTEND DEBUG: Question ID:", currentQuestion.question_id);
      console.log("🔍 FRONTEND DEBUG: Input fields:", currentQuestion.input_fields);
      console.log("🔍 FRONTEND DEBUG: Input fields length:", currentQuestion.input_fields?.length);
      
      if (currentQuestion.question_type === 'vitals_collection') {
        console.log("🔍 FRONTEND DEBUG: VITALS QUESTION DETECTED!");
        console.log("🔍 FRONTEND DEBUG: First input field:", currentQuestion.input_fields?.[0]);
      }
    }
  }, [currentQuestion]);

  // --- CORE LOGIC ---
  const sendToServer = async (userMessage = "", questionResponses = {}) => {
    if (apiStatus !== 'online') return;

    setIsAwaitingResponse(true);
    setCurrentQuestion(null);

    try {
      const response = await fetch(`${API_URL}/medical-consultation`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          session_id: sessionId,
          user_message: userMessage,
          question_responses: questionResponses,
        }),
      });

      if (!response.ok) {
        const errData = await response.json();
        throw new Error(errData.detail || "An API error occurred.");
      }

      const data = await response.json();
      console.log("🔍 FRONTEND DEBUG: Received response from backend:", data);
      handleBackendResponse(data);

    } catch (error) {
      const errorMessage = { text: `Error: ${error.message}`, sender: 'bot' };
      setMessages((prev) => [...prev, errorMessage]);
      speak(errorMessage.text);
    } finally {
      setIsAwaitingResponse(false);
    }
  };

  // Add this new function to handle direct server requests
  const sendToServerDirect = async (requestBody) => {
    if (apiStatus !== 'online') return;

    console.log("🔍 FRONTEND DEBUG: Sending direct request to server:", requestBody);
    setIsAwaitingResponse(true);
    setCurrentQuestion(null);

    try {
      const response = await fetch(`${API_URL}/medical-consultation`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(requestBody),
      });

      if (!response.ok) {
        const errData = await response.json();
        throw new Error(errData.detail || "An API error occurred.");
      }

      const data = await response.json();
      console.log("🔍 FRONTEND DEBUG: Received response from direct request:", data);
      handleBackendResponse(data);

    } catch (error) {
      const errorMessage = { text: `Error: ${error.message}`, sender: 'bot' };
      setMessages((prev) => [...prev, errorMessage]);
      speak(errorMessage.text);
    } finally {
      setIsAwaitingResponse(false);
    }
  };

  const handleSendMessage = async (text) => {
    if (!text.trim() || isAwaitingResponse) return;
    const userMessage = { text, sender: 'user' };
    setMessages((prev) => [...prev, userMessage]);
    await sendToServer(text);
  };

  // Updated handleQuestionResponse to handle vitals data
  const handleQuestionResponse = async (questionId, value, responseType = 'normal') => {
    if (isAwaitingResponse) return;
    
    console.log("🔍 FRONTEND DEBUG: handleQuestionResponse called with:", {
      questionId,
      value,
      responseType
    });
    
    // Handle vitals data differently
    if (responseType === 'vitals') {
      console.log("🔍 FRONTEND DEBUG: Processing vitals response:", value);
      const userMessage = { text: `Vital signs submitted: ${Object.keys(value).join(', ')}`, sender: 'user' };
      setMessages((prev) => [...prev, userMessage]);
      
      // Send vitals data in the correct format expected by backend
      const requestBody = {
        session_id: sessionId,
        user_message: "",
        question_responses: {},
        vital_signs: value  // This is the key - send as vital_signs, not question_responses
      };
      
      console.log("🔍 FRONTEND DEBUG: Sending vitals request body:", requestBody);
      await sendToServerDirect(requestBody);
    } else {
      // Handle regular question responses (existing functionality preserved)
      console.log("🔍 FRONTEND DEBUG: Processing normal question response");
      const userMessage = { text: `Selected: ${value}`, sender: 'user' };
      setMessages((prev) => [...prev, userMessage]);
      const questionResponses = { [questionId]: value };
      await sendToServer("", questionResponses);
    }
  };
  
  const handleBackendResponse = (data) => {
    console.log("🔍 FRONTEND DEBUG: handleBackendResponse called with:", data);
    
    const botMessage = { text: data.response_text, sender: 'bot' };
    setMessages((prev) => [...prev, botMessage]);
    speak(botMessage.text);

    if (data.conversation_ended) {
      console.log("🔍 FRONTEND DEBUG: Conversation ended, setting diagnosis and prescription");
      setCurrentQuestion(null);
      setFinalDiagnosis(data.diagnosis);
      setFinalPrescription(data.prescription);
    } else if (data.next_question) {
      console.log("🔍 FRONTEND DEBUG: Setting next question:", data.next_question);
      setCurrentQuestion(data.next_question);
    } else {
      console.log("🔍 FRONTEND DEBUG: No next question, clearing currentQuestion");
      setCurrentQuestion(null);
    }
  };

  // --- PRESCRIPTION HANDLING ---
  const handlePrintPrescription = async () => {
    try {
      const response = await fetch(`${API_URL}/print-prescription`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId, patient_name: "Patient" }),
      });
      if (!response.ok) throw new Error("Failed to generate PDF.");
      const data = await response.json();
      const link = document.createElement('a');
      link.href = `data:application/pdf;base64,${data.pdf_base64}`;
      link.download = data.filename;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    } catch (error) {
      alert(`Could not print prescription: ${error.message}`);
    }
  };

  // --- UTILITIES ---
  const speak = (text) => {
    if (!text) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    const voices = window.speechSynthesis.getVoices();
    const femaleVoice = voices.find(v => v.name.toLowerCase().includes('female') || v.name.includes('Zira') || v.name.includes('Google US English'));
    if (femaleVoice) utterance.voice = femaleVoice;
    
    utterance.onstart = () => setIsSpeaking(true);
    utterance.onend = () => setIsSpeaking(false);
    window.speechSynthesis.speak(utterance);
  };
  
  // --- RENDER ---
  return (
    <div className="app-container">
      <div className="video-player-container">
        <VideoPlayer isSpeaking={isSpeaking} ref={videoControlRef} />
      </div>
      <div className="chatbot-container">
        <div className="chatbot-header">Welcome to DocSpot</div>
        <div className="chatbot-body">
          <MessageList 
            messages={messages} 
            currentQuestion={currentQuestion}
            onQuestionResponse={handleQuestionResponse}
            finalDiagnosis={finalDiagnosis}
            finalPrescription={finalPrescription}
            onPrint={handlePrintPrescription}
            isAwaitingResponse={isAwaitingResponse}
          />
        </div>
        <div className="chatbot-footer">
          <ChatInput onSendMessage={handleSendMessage} disabled={apiStatus !== 'online' || isAwaitingResponse || currentQuestion || finalDiagnosis} />
        </div>
      </div>
    </div>
  );
};

export default Chatbot;