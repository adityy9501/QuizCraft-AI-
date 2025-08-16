import React, { useState, useEffect } from 'react';
import { startTest, submitAnswers } from '../services/api';

const MCQTest = ({ documentId, onTestComplete }) => {
  const [loading, setLoading] = useState(true);
  const [questions, setQuestions] = useState([]);
  const [currentQuestion, setCurrentQuestion] = useState(0);
  const [answers, setAnswers] = useState({});
  const [sessionId, setSessionId] = useState(null);
  const [difficulty, setDifficulty] = useState('medium');
  const [questionBatch, setQuestionBatch] = useState(1);
  const [timeLeft, setTimeLeft] = useState(600); // 10 minutes per batch
  const [error, setError] = useState('');

  useEffect(() => {
    initializeTest();
  }, [documentId]);

  useEffect(() => {
    if (timeLeft > 0) {
      const timer = setTimeout(() => setTimeLeft(timeLeft - 1), 1000);
      return () => clearTimeout(timer);
    } else {
      handleSubmitTest();
    }
  }, [timeLeft]);

  const initializeTest = async () => {
    try {
      setLoading(true);
      const response = await startTest(documentId);
      setQuestions(response.questions);
      setSessionId(response.session_id);
      setDifficulty(response.current_difficulty);
      setQuestionBatch(response.question_batch);
      setAnswers({});
      setCurrentQuestion(0);
      setTimeLeft(600);
    } catch (err) {
      setError('Error starting test: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const handleAnswerSelect = (questionIndex, answer) => {
    setAnswers(prev => ({
      ...prev,
      [questionIndex]: answer
    }));
  };

  const handleNextQuestion = () => {
    if (currentQuestion < questions.length - 1) {
      setCurrentQuestion(currentQuestion + 1);
    }
  };

  const handlePrevQuestion = () => {
    if (currentQuestion > 0) {
      setCurrentQuestion(currentQuestion - 1);
    }
  };

  const handleSubmitTest = async () => {
    try {
      setLoading(true);
      
      // Format answers for API
      const formattedAnswers = Object.entries(answers).map(([questionId, answer]) => ({
        question_id: parseInt(questionId),
        user_answer: answer
      }));

      const result = await submitAnswers(sessionId, formattedAnswers);
      onTestComplete(result, sessionId);
    } catch (err) {
      setError('Error submitting test: ' + (err.response?.data?.detail || err.message));
      setLoading(false);
    }
  };

  const formatTime = (seconds) => {
    const minutes = Math.floor(seconds / 60);
    const remainingSeconds = seconds % 60;
    return `${minutes}:${remainingSeconds.toString().padStart(2, '0')}`;
  };

  const getProgressPercentage = () => {
    return ((Object.keys(answers).length / questions.length) * 100).toFixed(0);
  };

  if (loading) {
    return (
      <div className="loading-container">
        <h2>Loading Test...</h2>
        <div className="spinner"></div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="error-container">
        <h2>Error</h2>
        <p>{error}</p>
        <button onClick={initializeTest}>Retry</button>
      </div>
    );
  }

  const currentQ = questions[currentQuestion];

  return (
    <div className="mcq-test-container">
      <div className="test-header">
        <div className="test-info">
          <h2>MCQ Test - Batch {questionBatch}</h2>
          <div className="difficulty-badge difficulty-{difficulty}">
            Difficulty: {difficulty.toUpperCase()}
          </div>
        </div>
        
        <div className="test-stats">
          <div className="timer">
            Time Left: {formatTime(timeLeft)}
          </div>
          <div className="progress">
            Progress: {getProgressPercentage()}% ({Object.keys(answers).length}/{questions.length})
          </div>
        </div>
      </div>

      <div className="question-container">
        <div className="question-header">
          <h3>Question {currentQuestion + 1} of {questions.length}</h3>
        </div>

        <div className="question-content">
          <h4>{currentQ.question}</h4>
          
          <div className="options-container">
            {Object.entries(currentQ.options).map(([key, value]) => (
              <div 
                key={key} 
                className={`option ${answers[currentQuestion] === key ? 'selected' : ''}`}
                onClick={() => handleAnswerSelect(currentQuestion, key)}
              >
                <input
                  type="radio"
                  name={`question-${currentQuestion}`}
                  value={key}
                  checked={answers[currentQuestion] === key}
                  onChange={() => handleAnswerSelect(currentQuestion, key)}
                />
                <label>
                  <strong>{key}.</strong> {value}
                </label>
              </div>
            ))}
          </div>
        </div>

        <div className="question-navigation">
          <button 
            onClick={handlePrevQuestion} 
            disabled={currentQuestion === 0}
            className="nav-btn prev-btn"
          >
            Previous
          </button>
          
          <div className="question-indicators">
            {questions.map((_, index) => (
              <span
                key={index}
                className={`question-indicator ${index === currentQuestion ? 'current' : ''} ${answers[index] ? 'answered' : ''}`}
                onClick={() => setCurrentQuestion(index)}
              >
                {index + 1}
              </span>
            ))}
          </div>
          
          {currentQuestion === questions.length - 1 ? (
            <button 
              onClick={handleSubmitTest}
              className="nav-btn submit-btn"
              disabled={Object.keys(answers).length === 0}
            >
              Submit Test
            </button>
          ) : (
            <button 
              onClick={handleNextQuestion}
              className="nav-btn next-btn"
            >
              Next
            </button>
          )}
        </div>
      </div>

      <div className="test-summary">
        <h4>Answer Summary:</h4>
        <p>Answered: {Object.keys(answers).length} / {questions.length}</p>
        <p>Remaining: {questions.length - Object.keys(answers).length}</p>
      </div>
    </div>
  );
};

export default MCQTest;
