export function formatTime(seconds: number | null): string {
  if (seconds == null) return '—'
  const d = new Date(seconds * 1000)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

export function submissionLabel(status: string): string {
  switch (status) {
    case 'correct':
      return '答案正确'
    case 'incorrect':
      return '答案错误'
    case 'already_solved':
      return '已解出，不重复计分'
    default:
      return status
  }
}

export function contestStatusLabel(status: string): string {
  switch (status) {
    case 'draft':
      return '未开始'
    case 'running':
      return '进行中'
    case 'paused':
      return '已暂停'
    case 'ended':
      return '已结束'
    default:
      return status
  }
}
