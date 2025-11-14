import axios from 'axios';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export const apiClient = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const api = {
  getBrands: () => apiClient.get('/api/brands'),
  getBrandSnippet: (brand: string) => apiClient.get(`/api/brands/${brand}/snippet`),
  uploadBrandDocument: (file: File, brand?: string) => {
    const formData = new FormData();
    formData.append('file', file);
    if (brand) formData.append('brand', brand);
    return apiClient.post('/api/brands/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  ingestBrandDocument: (filePath: string, brand?: string) => {
    const formData = new FormData();
    formData.append('file_path', filePath);
    if (brand) formData.append('brand', brand);
    return apiClient.post('/api/brands/ingest', formData);
  },

  previewPrompt: (data: any) => apiClient.post('/api/prompt/preview', data),
  getTemplates: (engineType: string = 'image') => 
    apiClient.get('/api/prompt/templates', { params: { engine_type: engineType } }),
  getPresets: () => apiClient.get('/api/prompt/presets'),

  generateImage: (data: any) => apiClient.post('/api/image/generate', data),

  generateVideo: (data: any) => apiClient.post('/api/video/generate', data),
  getVideoJobStatus: (jobId: string) => apiClient.get(`/api/video/job/${jobId}`),

  chat: (query: string, brand?: string) => 
    apiClient.post('/api/chat', { query, brand }),

  getMediaLibrary: (limit: number = 100) => 
    apiClient.get('/api/media', { params: { limit } }),
  getMediaItem: (itemId: string) => apiClient.get(`/api/media/${itemId}`),
  downloadMediaItem: (itemId: string) => apiClient.get(`/api/media/${itemId}/download`),

  clearVectorStore: () => apiClient.post('/api/settings/clear-vector-store'),
  clearOutputs: () => apiClient.post('/api/settings/clear-outputs'),
};
