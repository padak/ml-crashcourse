const API_BASE_URL = 'http://localhost:8000';

export interface HealthResponse {
  status: string;
  version?: string;
}

export async function fetchHealth(): Promise<HealthResponse> {
  const response = await fetch(`${API_BASE_URL}/api/health`);

  if (!response.ok) {
    throw new Error(`Health check failed: ${response.statusText}`);
  }

  return response.json();
}

export const apiClient = {
  fetchHealth,
};
