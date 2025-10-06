import axios from 'axios';

const api = axios.create({
  baseURL: 'http://localhost:8000/api',
  headers: {
    'Content-Type': 'application/json',
  },
});

// Settings API
export const settingsAPI = {
  getOpenAISettings: () => api.get('/settings/openai'),
  updateOpenAISettings: (data: {
    api_endpoint: string;
    api_key: string;
    model: string;
  }) => api.put('/settings/openai', data),
  testOpenAISettings: (data: {
    api_endpoint: string;
    api_key: string;
    model: string;
  }) => api.post('/settings/openai/test', data),
};

// MCP Servers API
export const mcpServersAPI = {
  list: () => api.get('/mcp-servers'),
  get: (id: string) => api.get(`/mcp-servers/${id}`),
  create: (data: {
    name: string;
    command: string;
    args: string[];
    env?: Record<string, string>;
  }) => api.post('/mcp-servers', data),
  update: (id: string, data: any) => api.put(`/mcp-servers/${id}`, data),
  delete: (id: string) => api.delete(`/mcp-servers/${id}`),
  start: (id: string) => api.post(`/mcp-servers/${id}/start`),
  stop: (id: string) => api.post(`/mcp-servers/${id}/stop`),
  test: (id: string) => api.post(`/mcp-servers/${id}/test`),
};

// Tools API
export const toolsAPI = {
  search: (query: string, limit?: number, category?: string) =>
    api.get('/tools/search', { params: { q: query, limit, category } }),
  get: (id: string) => api.get(`/tools/${id}`),
  favorite: (id: string, isFavorite: boolean) =>
    api.post(`/tools/${id}/favorite`, { is_favorite: isFavorite }),
  getFavorites: () => api.get('/tools/favorites/list'),
  getCategories: () => api.get('/tools/categories/list'),
};

// Logs API
export const logsAPI = {
  list: (params?: {
    mcp_server_id?: string;
    tool_id?: string;
    status?: string;
    limit?: number;
    offset?: number;
  }) => api.get('/logs', { params }),
};

// Dashboard API
export const dashboardAPI = {
  stats: () => api.get('/dashboard/stats'),
};

export default api;
