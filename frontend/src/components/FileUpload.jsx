import React, { useState } from 'react';
import { uploadDocument } from '../services/api';

const FileUpload = ({ onDocumentUploaded }) => {
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');

  const handleFileChange = (event) => {
    const selectedFile = event.target.files[0];
    if (selectedFile) {
      const fileType = selectedFile.name.toLowerCase();
      if (fileType.endsWith('.pdf') || fileType.endsWith('.docx') || fileType.endsWith('.txt')) {
        setFile(selectedFile);
        setError('');
      } else {
        setError('Please select a PDF, DOCX, or TXT file');
        setFile(null);
      }
    }
  };

  const handleUpload = async () => {
    if (!file) {
      setError('Please select a file first');
      return;
    }

    setUploading(true);
    setError('');

    try {
      const response = await uploadDocument(file);
      onDocumentUploaded(response.document_id, response.filename);
    } catch (err) {
      setError('Error uploading file: ' + (err.response?.data?.detail || err.message));
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="file-upload-container">
      <h2>Upload Your Document</h2>
      <div className="upload-section">
        <input
          type="file"
          onChange={handleFileChange}
          accept=".pdf,.docx,.txt"
          disabled={uploading}
        />
        <button 
          onClick={handleUpload} 
          disabled={!file || uploading}
          className="upload-btn"
        >
          {uploading ? 'Uploading...' : 'Upload Document'}
        </button>
      </div>
      
      {error && <div className="error-message">{error}</div>}
      
      {file && (
        <div className="file-info">
          <p>Selected file: {file.name}</p>
          <p>Size: {(file.size / 1024 / 1024).toFixed(2)} MB</p>
        </div>
      )}
      
      <div className="supported-formats">
        <h3>Supported Formats:</h3>
        <ul>
          <li>PDF documents (.pdf)</li>
          <li>Word documents (.docx)</li>
          <li>Text files (.txt)</li>
        </ul>
      </div>
    </div>
  );
};

export default FileUpload;
