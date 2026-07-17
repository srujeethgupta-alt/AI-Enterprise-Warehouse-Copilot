export type ChatRoute = 'document_rag' | 'inventory_lookup' | 'low_stock' | 'replenishment' | 'hybrid';
export interface Citation { document: string; page: number; chunk_id: string; }
export interface RetrievedChunk { chunk_id: string; filename: string; page_number: number; preview: string; }
export interface ChatRequest { question: string; top_k?: number; limit?: number; chat_id?: string; }
export interface ChatResponse { answer: string; route_used: ChatRoute; data: Record<string, unknown>[]; citations: Citation[]; retrieved_chunks: RetrievedChunk[]; chat_id: string; }
export interface StreamEvent { event: 'route' | 'retrieval' | 'data' | 'message' | 'citations' | 'done' | 'error'; data: any; }
export interface ChatMessage { role: 'user' | 'assistant'; content: string; route?: ChatRoute; data?: Record<string, unknown>[]; citations?: Citation[]; documents?: string[]; streaming?: boolean; }
