/**
 * Write Embedding Response Type
 */
export interface WriteEmbeddingRes {
  qaId: string;
}

/**
 * Read Embedding Response Type
 */
export interface ReadEmbeddingRes {
  id: string;
  question: string;
  answer: string;
  questionVector?: number[];
  answerVector?: number[];
  source?: string;
  category?: string | null;
  created_by?: string;
  created_by_name?: string;
  created_at?: string;
  updated_at?: string;
  readTime?: number;
}
