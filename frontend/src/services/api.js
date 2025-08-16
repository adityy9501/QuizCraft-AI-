import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000/api/v1';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const uploadDocument = async (file) => {
  const formData = new FormData();
  formData.append('file', file);
  
  const response = await api.post('/upload-document/', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  
  return response.data;
};

export const startTest = async (documentId) => {
  const response = await api.post(`/start-test/?document_id=${documentId}`);
  return response.data;
};

export const submitAnswers = async (sessionId, answers) => {
  const response = await api.post(`/submit-answers/?session_id=${sessionId}`, answers);
  return response.data;
};

export const continueTest = async (sessionId, continueTest) => {
  const response = await api.post('/continue-test/', {
    session_id: sessionId,
    continue_test: continueTest,
  });
  return response.data;
};

export const getTestResults = async (sessionId) => {
  const response = await api.get(`/test-results/${sessionId}`);
  return response.data;
};

export default api;
