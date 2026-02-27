import axios from "axios";
import { logger } from "../utils/logger.js";
import { EnquiryError, EnquiryErrorType } from "../utils/errorMapper.js";
import type { CreateEnquiryInput } from "../validations/enquiry.js";
import { Readable } from "stream";
import { settings } from "../config/validateEnv.js";

export async function createEnquiryStream(input: CreateEnquiryInput): Promise<Readable> {
  const config = settings.getConfig();
  logger.info("[Enquiry] Processing streaming enquiry request", { userId: input.userId, questionLength: input.question.length });

  try {
    logger.info("[Enquiry] Calling AI Agent Server", { url: config.AI_AGENT_SERVER_URL });

    const response = await axios.post(
      `${config.AI_AGENT_SERVER_URL}/enquiry/answer`,
      {
        question: input.question,
        userId: input.userId,
        userName: input.userName,
      },
      {
        timeout: 60000,
        responseType: "stream",
      }
    );

    logger.info("[Enquiry] Successfully connected to AI Agent Server stream");
    return response.data;
  } catch (error) {
    logger.error("[Enquiry] Failed to process enquiry", { error: error instanceof Error ? error.message : String(error) });

    if (axios.isAxiosError(error)) {
      if (error.code === "ECONNREFUSED") {
        logger.error("[Enquiry] AI Agent Server connection refused");
        throw new EnquiryError("AI Agent Server is not available", EnquiryErrorType.SERVICE_UNAVAILABLE, 503);
      }
      if (error.code === "ECONNABORTED" || error.code === "ETIMEDOUT") {
        logger.error("[Enquiry] AI Agent Server request timed out", { code: error.code });
        throw new EnquiryError("AI Agent Server request timed out", EnquiryErrorType.GATEWAY_TIMEOUT, 504);
      }
      if (error.response) {
        logger.error("[Enquiry] AI Agent Server returned error", { status: error.response.status });
        throw new EnquiryError("Failed to process enquiry", EnquiryErrorType.AI_AGENT_ERROR, error.response.status);
      }
      if (error.request) {
        logger.error("[Enquiry] No response received from AI Agent Server", { code: error.code });
        throw new EnquiryError("AI Agent Server did not respond", EnquiryErrorType.BAD_GATEWAY, 502);
      }
    }

    logger.error("[Enquiry] Unexpected error occurred");
    throw new EnquiryError("Failed to process enquiry", EnquiryErrorType.AI_AGENT_ERROR, 500);
  }
}
