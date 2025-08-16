import React, { useState, useEffect } from 'react';
import { getTestResults } from '../services/api';

const TestComplete = ({ sessionId, onStartNewTest }) => {
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    fetchResults();
  }, [sessionId]);

  const fetchResults = async () => {
    try {
      const data = await getTestResults(sessionId);
      setResults(data);
    } catch (err) {
      setError('Error fetching results: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const getPerformanceColor = (percentage) => {
    if (percentage >= 80) return '#4CAF50';
    if (percentage >= 60) return '#FF9800';
    return '#F44336';
  };

  if (loading) {
    return (
      <div className="loading-container">
        <h2>Loading Results...</h2>
        <div className="spinner"></div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="error-container">
        <h2>Error</h2>
        <p>{error}</p>
        <button onClick={fetchResults}>Retry</button>
      </div>
    );
  }

  return (
    <div className="test-complete-container">
      <div className="completion-header">
        <h1>🎉 Test Completed!</h1>
        <p>Congratulations on completing the adaptive MCQ test!</p>
      </div>

      <div className="final-score-section">
        <div className="final-score-display">
          <div 
            className="score-circle-large"
            style={{ borderColor: getPerformanceColor(results.percentage) }}
          >
            <div className="final-score">
              {results.correct_answers}/{results.total_questions}
            </div>
            <div 
              className="final-percentage"
              style={{ color: getPerformanceColor(results.percentage) }}
            >
              {results.percentage.toFixed(1)}%
            </div>
          </div>
        </div>

        <div className="performance-summary">
          <h2 style={{ color: getPerformanceColor(results.percentage) }}>
            {results.performance_level}
          </h2>
          <div className="summary-stats">
            <div className="stat-item">
              <span className="stat-label">Total Questions:</span>
              <span className="stat-value">{results.total_questions}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">Correct Answers:</span>
              <span className="stat-value correct">{results.correct_answers}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">Wrong Answers:</span>
              <span className="stat-value incorrect">
                {results.total_questions - results.correct_answers}
              </span>
            </div>
            <div className="stat-item">
              <span className="stat-label">Final Difficulty:</span>
              <span className={`stat-value difficulty-${results.final_difficulty}`}>
                {results.final_difficulty.toUpperCase()}
              </span>
            </div>
          </div>
        </div>
      </div>

      <div className="detailed-results">
        <h3>Question Details</h3>
        <div className="questions-review">
          {results.questions.map((q, index) => (
            <div key={index} className={`question-review ${q.is_correct ? 'correct' : 'incorrect'}`}>
              <div className="question-header-review">
                <span className="question-number">Q{index + 1}</span>
                <span className={`difficulty-badge-small difficulty-${q.difficulty}`}>
                  {q.difficulty}
                </span>
                <span className={`result-badge ${q.is_correct ? 'correct' : 'incorrect'}`}>
                  {q.is_correct ? '✓' : '✗'}
                </span>
              </div>
              
              <div className="question-text">{q.question}</div>
              
              <div className="answers-comparison">
                <div className="answer-row">
                  <span className="answer-label">Your Answer:</span>
                  <span className={`answer-value ${q.is_correct ? 'correct' : 'incorrect'}`}>
                    {q.user_answer}
                  </span>
                </div>
                {!q.is_correct && (
                  <div className="answer-row">
                    <span className="answer-label">Correct Answer:</span>
                    <span className="answer-value correct">{q.correct_answer}</span>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="performance-analysis">
        <h3>Performance Analysis</h3>
        <div className="analysis-content">
          {results.percentage >= 80 ? (
            <div className="analysis-excellent">
              <h4>🌟 Outstanding Performance!</h4>
              <p>You've demonstrated excellent mastery of the material. Your ability to handle increasingly difficult questions shows deep understanding.</p>
            </div>
          ) : results.percentage >= 60 ? (
            <div className="analysis-good">
              <h4>👍 Good Performance!</h4>
              <p>You have a solid understanding of the material. Focus on the areas where you missed questions to further improve your knowledge.</p>
            </div>
          ) : (
            <div className="analysis-improvement">
              <h4>📚 Room for Improvement</h4>
              <p>This is a great learning opportunity! Review the material and focus on the concepts covered in the questions you missed.</p>
            </div>
          )}

          <div className="difficulty-progression">
            <h4>Difficulty Progression</h4>
            <p>
              The test adapted to your performance level, ending at <strong>{results.final_difficulty}</strong> difficulty. 
              This adaptive approach ensures you're challenged appropriately while building confidence.
            </p>
          </div>
        </div>
      </div>

      <div className="action-section">
        <button 
          onClick={onStartNewTest}
          className="new-test-btn"
        >
          Start New Test
        </button>
        
        <button 
          onClick={() => window.print()}
          className="print-results-btn"
        >
          Print Results
        </button>
      </div>

      <div className="recommendations">
        <h3>Recommendations</h3>
        <ul>
          <li>Review questions you answered incorrectly</li>
          <li>Study the concepts related to your weak areas</li>
          <li>Practice regularly to improve retention</li>
          <li>Try another test to track your improvement</li>
        </ul>
      </div>
    </div>
  );
};

export default TestComplete;
