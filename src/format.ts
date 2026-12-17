export function formatTime(seconds: number | null): string {  // 秒级时间戳 → YYYY-MM-DD HH:mm
  if (seconds == null) return '—'
  const d = new Date(seconds * 1000)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

export function contestStatusLabel(status: string): string {  // 比赛状态 → 中文标签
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
