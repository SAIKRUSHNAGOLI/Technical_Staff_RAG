import { z } from "zod";
import { logger } from "../utils/logger.js";

const envSchema = z.object({
  AZURE_OPENAI_ENDPOINT: z.string().url(),
  AZURE_OPENAI_API_KEY: z.string().min(1),
  AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME: z.string().min(1),
  AZURE_SEARCH_ENDPOINT: z.string().url(),
  AZURE_SEARCH_API_KEY: z.string().min(1),
  AZURE_SEARCH_INDEX_NAME: z.string().min(1),
  AZURE_OPENAI_API_VERSION: z.string().default("2024-12-01-preview"),
  AI_AGENT_SERVER_URL: z.string().url().default("http://localhost:8222"),
});

export type Config = z.infer<typeof envSchema>;

class Settings {
  private config: Config | null = null;

  getConfig(): Config {
    if (!this.config) {
      this.config = envSchema.parse(process.env);
    }
    return this.config;
  }
}

export const settings = new Settings();

export function validateRequiredEnvVars() {
  try {
    settings.getConfig();
    logger.info("All required environment variables are configured");
  } catch (error) {
    if (error instanceof z.ZodError) {
      logger.error("Environment variable validation failed", { errors: error.errors });
      logger.error("Application startup failed!");
      logger.error("Invalid or missing environment variables:");
      error.errors.forEach((err) => {
        logger.error(`${err.path.join('.')}: ${err.message}`);
      });
      logger.error("Please configure these in system-server/.env file");
    }
    process.exit(1);
  }
}
