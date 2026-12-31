
const API_URL =
  import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

export async function apiRequest(
  path,
  { method = 'GET', body, token } = {}
) {
  const headers = {}

  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  let requestBody

  if (body instanceof URLSearchParams) {
    headers['Content-Type'] =
      'application/x-www-form-urlencoded'

    requestBody = body
  } else if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
    requestBody = JSON.stringify(body)
  }

  const response = await fetch(`${API_URL}${path}`, {
    method,
    headers,
    body: requestBody,
  })

  if (response.status === 204) {
    return null
  }

  const data = await response.json().catch(() => null)

  if (!response.ok) {
    let message = `Request failed (${response.status})`

    if (typeof data?.detail === 'string') {
      message = data.detail
    } else if (Array.isArray(data?.detail)) {
      message = data.detail
        .map((error) => error.msg)
        .join(', ')
    }

    const error = new Error(message)
    error.status = response.status

    throw error
  }

  return data
}

// Health API

export function checkHealth() {
  return apiRequest('/health')
}

// Authentication APIs

export function registerUser(email, password) {
  return apiRequest('/auth/register', {
    method: 'POST',
    body: { email, password },
  })
}

export function loginUser(email, password) {
  const body = new URLSearchParams({
    username: email,
    password,
  })

  return apiRequest('/auth/login', {
    method: 'POST',
    body,
  })
}

export function getCurrentUser(token) {
  return apiRequest('/auth/me', { token })
}

// Project APIs

export function listProjects(token) {
  return apiRequest('/projects', { token })
}

export function getProject(token, projectId) {
  return apiRequest(`/projects/${projectId}`, {
    token,
  })
}

export function createProject(token, projectData) {
  return apiRequest('/projects', {
    method: 'POST',
    body: projectData,
    token,
  })
}

export function updateProject(
  token,
  projectId,
  projectData
) {
  return apiRequest(`/projects/${projectId}`, {
    method: 'PATCH',
    body: projectData,
    token,
  })
}

export function deleteProject(token, projectId) {
  return apiRequest(`/projects/${projectId}`, {
    method: 'DELETE',
    token,
  })
}

// Test Run APIs

export function createTestRun(token, projectId) {
  return apiRequest(
    `/projects/${projectId}/test-runs`,
    {
      method: 'POST',
      token,
    }
  )
}

export function listTestRuns(token, projectId) {
  return apiRequest(
    `/projects/${projectId}/test-runs`,
    { token }
  )
}

export function getTestRun(token, runId) {
  return apiRequest(`/test-runs/${runId}`, {
    token,
  })
}

export function executeTestRun(token, runId) {
  return apiRequest(
    `/test-runs/${runId}/execute`,
    {
      method: 'POST',
      token,
    }
  )
}

export function deleteAccount(token, password) {
  return apiRequest('/auth/me', {
    method: 'DELETE',
    body: { password },
    token,
  })
}