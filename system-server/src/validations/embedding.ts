import { z } from "zod";

export const writeEmbeddingSchema = z.object({
    qaId: z.string().min(1, "QA ID is required"),
    question: z.string().min(1, "Question is required"),
    answer: z.string().min(1, "Answer is required"),
    source: z.string().optional(),
    category: z.string().optional(),
    createdBy: z.string().optional(),
    createdByName: z.string().optional(),
});

export const chunkIdSchema = z.object({
    chunkId: z.string().min(1, "Chunk ID is required"),
});

export type WriteEmbeddingInput = z.infer<typeof writeEmbeddingSchema>;
