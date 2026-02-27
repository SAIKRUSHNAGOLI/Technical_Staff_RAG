import axios from "axios";
import { logger } from "../utils/logger.js";
import { settings } from "../config/validateEnv.js";

export async function generateEmbedding(text: string): Promise<number[]> {
  const config = settings.getConfig();
  
  try {
    const response = await axios.post(
      `${config.AZURE_OPENAI_ENDPOINT}/openai/deployments/${config.AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME}/embeddings?api-version=${config.AZURE_OPENAI_API_VERSION}`,
      { input: text },
      {
        headers: {
          "api-key": config.AZURE_OPENAI_API_KEY,
          "Content-Type": "application/json",
        },
        timeout: 30000, // 30 seconds
      }
    );
    
    const embedding = response.data?.data?.[0]?.embedding;
    if (!embedding || !Array.isArray(embedding)) {
      throw new Error("Invalid embedding response structure from Azure OpenAI");
    }
    return embedding;
  } catch (error) {
    logger.error("Failed to generate embedding", { error });
    throw error;
  }
}
