import React, { useState } from 'react';
import './App.css';
import FileUpload from './components/FileUpload';
import MCQTest from './components/MCQTest';
import Results from './components/Results';
import TestComplete from './components/TestComplete';
import { continueTest } from './services/api';

const App = () => {
  const [currentStep, setCurrentStep] = useState('upload'); // upload, test, results, complete
  const [documentId, setDocumentId] = useState(null);
  const [documentName, setDocumentName] = useState('');
  const [sessionId, setSessionId] = useState(null);
  const [currentResult, setCurrentResult] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleDocumentUploaded = (docId, filename) => {
    setDocumentId(docId);
    setDocumentName(filename);
    setCurrentStep('test');
  };

  const handleTestComplete = (result, session_id) => {
    setCurrentResult(result);
    setSessionId(session_id);
    setCurrentStep('results');
  };

  const handleContinueTest = async () => {
    try {
      setLoading(true);
      const response = await continueTest(sessionId, true);
      
      if (response.session_id) {
        // New batch of questions available
        setCurrentStep('test');
      } else {
        // Test ended
        setCurrentStep('complete');
      }
    } catch (error) {
      console.error('Error continuing test:', error);
      alert('Error continuing test: ' + (error.response?.data?.detail || error.message));
    } finally {
      setLoading(false);
    }
  };

  const handleEndTest = async () => {
    try {
      setLoading(true);
      await continueTest(sessionId, false);
      setCurrentStep('complete');
    } catch (error) {
      console.error('Error ending test:', error);
      alert('Error ending test: ' + (error.response?.data?.detail || error.message));
    } finally {
      setLoading(false);
    }
  };

  const handleStartNewTest = () => {
    setCurrentStep('upload');
    setDocumentId(null);
    setDocumentName('');
    setSessionId(null);
    setCurrentResult(null);
  };

  if (loading) {
    return (
      <div className="app">
        <div className="loading-container">
          <h2>Processing...</h2>
          <div className="spinner"></div>
        </div>
      </div>
    );
  }

  return (
    <div className="app">
      <header className="app-header">
        <h1>🧠 Adaptive MCQ Test Generator</h1>
        <p>Upload your document and take an intelligent test that adapts to your performance</p>
      </header>

      <main className="app-main">
        {currentStep === 'upload' && (
          <FileUpload onDocumentUploaded={handleDocumentUploaded} />
        )}

        {currentStep === 'test' && (
          <div>
            <div className="document-info">
              <p>📄 Testing on: <strong>{documentName}</strong></p>
            </div>
            <MCQTest 
              documentId={documentId} 
              onTestComplete={handleTestComplete} 
            />
          </div>
        )}

        {currentStep === 'results' && (
          <Results 
            result={currentResult}
            onContinueTest={handleContinueTest}
            onEndTest={handleEndTest}
          />
        )}

        {currentStep === 'complete' && (
          <TestComplete 
            sessionId={sessionId}
            onStartNewTest={handleStartNewTest}
          />
        )}
      </main>

      <footer className="app-footer">
        <p>Powered by LangGraph, ChromaDB, and Google Gemini AI</p>
      </footer>
    </div>
  );
};

export default App;
