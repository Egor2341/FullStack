export interface Exchange {
  rates: Record<string, number>
  updated_at: string
  stale: boolean
  message: string | null
}
