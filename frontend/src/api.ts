export async function api<T = any>(path: string, method = 'GET', body?: unknown): Promise<T> {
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
    const detail = data && typeof data.detail === 'string' ? data.detail : '请求失败，请检查输入'
    const error = new Error(detail) as Error & { status?: number }
    error.status = response.status
    throw error
  }
  return data as T
}

export async function uploadFile<T = any>(path: string, file: File): Promise<T> {
  const form = new FormData()
  form.append('file', file)
  const response = await fetch('/api' + path, {
    method: 'POST',
    credentials: 'include',
    body: form,
  })
  let data: any = null
  try {
    data = await response.json()
  } catch {
    /* 空响应体 */
  }
  if (!response.ok) {
    const detail = data && typeof data.detail === 'string' ? data.detail : '上传失败'
    const error = new Error(detail) as Error & { status?: number }
    error.status = response.status
    throw error
  }
  return data as T
}
