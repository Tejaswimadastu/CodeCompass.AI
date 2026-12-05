import axiosClient from './axiosClient';

export const documentationApi = {
  analyze: async (repositoryId) => {
    const response = await axiosClient.post(`/documentation/analyze/${repositoryId}`);
    return response.data;
  },

  uploadTemplate: async (repositoryId, file) => {
    const formData = new FormData();
    formData.append('repository_id', repositoryId);
    formData.append('file', file);
    const response = await axiosClient.post('/documentation/upload-template', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
  },

  generateDraft: async (repositoryId, payload) => {
    const response = await axiosClient.post(
      `/documentation/generate-draft/${repositoryId}`,
      payload,
      { timeout: 120000 }
    );
    return response.data;
  },

  getDraft: async (draftId) => {
    const response = await axiosClient.get(`/documentation/draft/${draftId}`);
    return response.data;
  },

  updateDraft: async (draftId, sections) => {
    const response = await axiosClient.put(`/documentation/draft/${draftId}`, { sections });
    return response.data;
  },

  regenerateSection: async (draftId, sectionId) => {
    const response = await axiosClient.post(
      `/documentation/draft/${draftId}/regenerate/${encodeURIComponent(sectionId)}`
    );
    return response.data;
  },

  finalize: async (draftId) => {
    const response = await axiosClient.post(`/documentation/finalize/${draftId}`);
    return response.data;
  },

  download: async (documentId) => {
    const response = await axiosClient.get(`/documentation/download/${documentId}`, {
      responseType: 'blob',
    });
    return response.data;
  },
};
