function errorMessage(data: any, fallback: string): string {  // 从响应体提取错误提示（优先 message，其次 detail）
  if (data && typeof data.message === 'string' && data.message) return data.message
  if (data && typeof data.detail === 'string' && data.detail) return data.detail
  return fallback
}

export async function api<T = any>(path: string, method = 'GET', body?: unknown): Promise<T> {  // 统一请求：加 /api 前缀、带 Cookie、非 2xx 抛中文错误
  const response = await fetch('/api' + path, {
    method,
    credentials: 'include',
    headers: body !== undefined ? { 'Content-Type': 'application/json' } : {},
    body: body !== undefined ? JSON.stringify(body) : undefined,
  })
  if (response.status === 204) return undefined as T

  let data: any = null
  try {
    data = await response.json()
  } catch {
    /* 空响应体 */
  }
  if (!response.ok) {
    const error = new Error(errorMessage(data, '请求失败，请检查输入')) as Error & { status?: number; code?: number }
    error.status = response.status
    error.code = data && typeof data.code === 'number' ? data.code : response.status
    throw error
  }
  return data as T
}
