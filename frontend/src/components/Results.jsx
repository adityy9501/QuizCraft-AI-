import React from 'react';

const Results = ({ result, onContinueTest, onEndTest }) => {
  const getPerformanceColor = (percentage) => {
    if (percentage >= 80) return 'excellent';
    if (percentage >= 60) return 'good';
    return 'poor';
  };

  const getEncouragementMessage = (percentage) => {
    if (percentage >= 80) {
      return "Excellent work! You're mastering this material.";
    } else if (percentage >= 60) {
      return "Good job! You're on the right track.";
    } else {
      return "Don't give up! Practice makes perfect.";
    }
  };

  return (
    <div className="results-container">
      <div className="results-header">
        <h2>Test Results</h2>
      </div>

      <div className="score-display">
        <div className={`score-circle ${getPerformanceColor(result.percentage)}`}>
          <div className="score-number">
            {result.score}/{result.total_questions}
          </div>
          <div className="score-percentage">
            {result.percentage.toFixed(1)}%
          </div>
        </div>
        
        <div className="performance-info">
          <h3 className={`performance-level ${getPerformanceColor(result.percentage)}`}>
            {result.performance_level}
          </h3>
          <p className="encouragement">
            {getEncouragementMessage(result.percentage)}
          </p>
        </div>
      </div>

      <div className="test-details">
        <div className="detail-item">
          <span className="label">Current Difficulty:</span>
          <span className={`value difficulty-${result.difficulty}`}>
            {result.difficulty.toUpperCase()}
          </span>
        </div>
        <div className="detail-item">
          <span className="label">Correct Answers:</span>
          <span className="value">{result.score}</span>
        </div>
        <div className="detail-item">
          <span className="label">Wrong Answers:</span>
          <span className="value">{result.total_questions - result.score}</span>
        </div>
        <div className="detail-item">
          <span className="label">Accuracy:</span>
          <span className="value">{result.percentage.toFixed(1)}%</span>
        </div>
      </div>

      <div className="difficulty-explanation">
        <h4>Next Difficulty Level:</h4>
        <p>
          {result.percentage >= 80 
            ? "Based on your excellent performance, the difficulty will increase for the next batch."
            : result.percentage >= 60 
            ? "Your performance is good! The difficulty will remain at a similar level."
            : "Don't worry! The difficulty will be adjusted to help you improve."
          }
        </p>
      </div>

      <div className="action-buttons">
        <button 
          onClick={onContinueTest}
          className="continue-btn"
        >
          Continue Test (Next 10 Questions)
        </button>
        
        <button 
          onClick={onEndTest}
          className="end-btn"
        >
          End Test & View Full Results
        </button>
      </div>

      <div className="tips-section">
        <h4>Tips for Improvement:</h4>
        <ul>
          <li>Review the material related to questions you missed</li>
          <li>Pay attention to key concepts and definitions</li>
          <li>Take your time to read each question carefully</li>
          <li>Practice regularly to improve retention</li>
        </ul>
      </div>
    </div>
  );
};

export default Results;
