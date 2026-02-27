import { SearchClient, AzureKeyCredential } from "@azure/search-documents";
import { logger } from "../utils/logger.js";
import { AppError } from "../utils/errorMapper.js";
import { generateEmbedding } from "./embeddingGenerator.js";
import { settings } from "../config/validateEnv.js";

const config = settings.getConfig();
const searchClient = new SearchClient(
  config.AZURE_SEARCH_ENDPOINT,
  config.AZURE_SEARCH_INDEX_NAME,
  new AzureKeyCredential(config.AZURE_SEARCH_API_KEY)
);
const sanitizeText = (text: string) => text.replace(/["\\]/g, ' ');

export async function writeEmbedding(qaId: string, question: string, answer: string, createdBy: string, createdByName: string, source?: string, category?: string) {
  const startTime = Date.now();
  logger.info("Writing embedding to vector DB", { qaId });

  const sanitizedQuestion = sanitizeText(question);
  const sanitizedAnswer = sanitizeText(answer);

  const [questionVector, answerVector] = await Promise.all([
    generateEmbedding(sanitizedQuestion),
    generateEmbedding(sanitizedAnswer)
  ]);

  const uploadStart = Date.now();
  const timestamp = new Date().toISOString();
  const result = await searchClient.uploadDocuments([{
    id: qaId,
    question: sanitizedQuestion,
    answer: sanitizedAnswer,
    questionVector,
    answerVector,
    source: source || "MANUAL",
    category: category || null,
    created_by: createdBy,
    created_by_name: createdByName,
    created_at: timestamp,
    updated_at: timestamp
  }]);
  const failures = result.results?.filter(r => !r.succeeded);
  if (failures?.length) {
    logger.error("Embedding write failed", { qaId, failures });
    throw new AppError("Embedding write failed", "EMBEDDING_WRITE_FAILED", 502);
  }
  const uploadTime = Date.now() - uploadStart;

  const totalTime = Date.now() - startTime;
  logger.info("Embedding written successfully", { qaId, uploadTime, totalTime });

  return { qaId, uploadTime, totalTime };
}

export async function updateEmbedding(qaId: string, question: string, answer: string, source?: string, category?: string) {
  const startTime = Date.now();
  logger.info("Updating embedding in vector DB", { qaId });

  const sanitizedQuestion = sanitizeText(question);
  const sanitizedAnswer = sanitizeText(answer);

  const [questionVector, answerVector] = await Promise.all([
    generateEmbedding(sanitizedQuestion),
    generateEmbedding(sanitizedAnswer)
  ]);

  const uploadStart = Date.now();
  const result = await searchClient.mergeOrUploadDocuments([{
    id: qaId,
    question: sanitizedQuestion,
    answer: sanitizedAnswer,
    questionVector,
    answerVector,
    source: source || "MANUAL",
    category: category || null,
    updated_at: new Date().toISOString(),
  }]);
  const failures = result.results?.filter(r => !r.succeeded);
  if (failures?.length) {
    logger.error("Embedding update failed", { qaId, failures });
    throw new AppError("Embedding update failed", "EMBEDDING_UPDATE_FAILED", 502);
  }
  const uploadTime = Date.now() - uploadStart;

  const totalTime = Date.now() - startTime;
  logger.info("Embedding updated successfully", { qaId, uploadTime, totalTime });

  return { qaId, uploadTime, totalTime };
}

export async function deleteEmbedding(qaId: string) {
  const startTime = Date.now();
  logger.info("Deleting embedding from vector DB", { qaId });

  await searchClient.deleteDocuments([{ id: qaId }]);

  const totalTime = Date.now() - startTime;
  logger.info("Embedding deleted successfully", { qaId, deleteTime: totalTime });

  return { qaId, deleteTime: totalTime };
}

export async function readEmbedding(qaId: string) {
  const startTime = Date.now();
  logger.info("Reading embedding from vector DB", { qaId });

  try {
    const result = await searchClient.getDocument(qaId);

    const totalTime = Date.now() - startTime;
    logger.info("Embedding read successfully", { qaId, readTime: totalTime });

    return { ...result, readTime: totalTime };
  } catch (error: unknown) {
    if (error && typeof error === 'object' && 'statusCode' in error && (error as { statusCode: number }).statusCode === 404) {
      throw new AppError("Embedding not found", "EMBEDDING_NOT_FOUND", 404);
    }
    throw error;
  }
}
