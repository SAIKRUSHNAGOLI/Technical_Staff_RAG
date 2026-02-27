import { z } from "zod";
import { writeEmbeddingSchema, chunkIdSchema } from "../../validations/embedding.js";

/**
 * Write Embedding Request Type
 */
export type WriteEmbeddingReq = z.infer<typeof writeEmbeddingSchema>;

/**
 * Read Embedding Request Type
 */
export type ReadEmbeddingReq = z.infer<typeof chunkIdSchema>;
