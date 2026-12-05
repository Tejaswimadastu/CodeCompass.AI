import axiosClient from './axiosClient';

export const repoApi = {
  uploadZip: async (file) => {
    const formData = new FormData();
    formData.append('file', file);
    const response = await axiosClient.post('/repository/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  importGithubRepo: async (githubUrl) => {
    const response = await axiosClient.post('/repository/github', { github_url: githubUrl });
    return response.data;
  },

  listRepositories: async () => {
    const response = await axiosClient.get('/repository/list');
    return response.data;
  },

  getRepositoryDetails: async (id) => {
    const response = await axiosClient.get(`/repository/${id}`);
    return response.data;
  },

  getFileTree: async (id) => {
    const response = await axiosClient.get(`/repository/${id}/files`);
    return response.data;
  },

  getScannerResult: async (id) => {
    const response = await axiosClient.get(`/repository/${id}/scan`);
    return response.data;
  },

  getASTMetadata: async (id) => {
    const response = await axiosClient.get(`/repository/${id}/metadata`);
    return response.data;
  },

  getFileContent: async (id, path) => {
    const response = await axiosClient.get(`/repository/${id}/file-content`, {
      params: { path }
    });
    return response.data;
  },

  indexSemanticCode: async (id) => {
    const response = await axiosClient.post(`/repository/${id}/semantic-index`);
    return response.data;
  },

  searchSemanticCode: async (id, query, topK = 5) => {
    const response = await axiosClient.post(`/repository/${id}/semantic-search`, {
      query,
      top_k: topK,
    }, { timeout: 180000 });
    return response.data;
  },

  chatAboutRepository: async (id, message, history) => {
    const response = await axiosClient.post(`/repository/${id}/chat`, {
      message,
      history,
    }, { timeout: 600000 });
    return response.data;
  },

  deleteRepository: async (id) => {
    const response = await axiosClient.delete(`/repository/${id}`);
    return response.data;
  }
};
