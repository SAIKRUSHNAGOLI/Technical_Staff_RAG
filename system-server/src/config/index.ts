/**
 * Centralized Configuration for System Server
 * Validates and preloads all environment variables at startup using Zod
 */

import { z } from "zod";
import { logger } from "../utils/logger.js";

/**
 * Zod schema for environment variable validation (like Pydantic in FastAPI)
 */
const ConfigSchema = z.object({
    AI_AGENT_SERVER_URL: z.string().url("Must be a valid URL"),
    JWT_SECRET: z.string().min(32, "JWT_SECRET must be at least 32 characters"),
    PORT: z.string().default("3755").transform(Number).pipe(z.number().int().min(0).max(65535)),
    NODE_ENV: z.enum(["dev", "prod", "test"]).default("dev"),
});

export interface AppConfig {
    aiAgentServerUrl: string;
    jwtSecret: string;
    port: number;
    nodeEnv: string;
}

class ConfigurationError extends Error {
    constructor(message: string) {
        super(message);
        this.name = "ConfigurationError";
    }
}


function loadConfig(): AppConfig {
    try {
        const validated = ConfigSchema.parse({
            AI_AGENT_SERVER_URL: process.env.AI_AGENT_SERVER_URL,
            JWT_SECRET: process.env.JWT_SECRET,
            PORT: process.env.PORT,
            NODE_ENV: process.env.NODE_ENV,
        });

        return {
            aiAgentServerUrl: validated.AI_AGENT_SERVER_URL,
            jwtSecret: validated.JWT_SECRET,
            port: validated.PORT,
            nodeEnv: validated.NODE_ENV,
        };
    } catch (error) {
        if (error instanceof z.ZodError) {
            const errorMessages = error.errors.map(
                (err) => `${err.path.join(".")}: ${err.message}`
            ).join(", ");
            throw new ConfigurationError(
                `Configuration validation failed: ${errorMessages}`
            );
        }
        throw error;
    }
}

let config: AppConfig | null = null;


export function initializeConfig(): void {
    if (config) {
        logger.warn("Configuration already initialized");
        return;
    }
    config = loadConfig();
    logger.info("✅Configuration loaded successfully");
}


export function getConfig(): AppConfig {
    if (!config) {
        throw new ConfigurationError(
            "Configuration not initialized. Call initializeConfig() first."
        );
    }
    return config;
}
