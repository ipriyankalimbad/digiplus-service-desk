export type Priority = 'LOW' | 'MEDIUM' | 'HIGH'
export type Category = 'NETWORK' | 'SOFTWARE' | 'HARDWARE' | 'DATABASE' | 'SECURITY' | 'ACCESS' | 'EMAIL' | 'OTHER'

export interface Incident {
  id: number
  incident_number: string
  title: string
  description: string
  status: 'OPEN' | 'IN_PROGRESS' | 'RESOLVED'
  priority: Priority
  category: Category
  created_at: string
  updated_at: string
  resolved_at?: string | null
  resolution?: string | null
  ai_analysis?: any
  ai_generated_summary?: string | null
}

export interface KnowledgeResult {
  id: number
  title: string
  category: Category
  source?: string
  similarity_score: number
}
