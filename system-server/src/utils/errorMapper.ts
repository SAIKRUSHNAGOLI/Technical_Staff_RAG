import { Prisma } from "@prisma/qa-client";

export class AppError extends Error {
  constructor(
    message: string,
    public code: string,
    public statusCode: number = 500,
    options?: ErrorOptions
  ) {
    super(message, options);
    this.name = "AppError";
  }
}

export enum EnquiryErrorType {
  SERVICE_UNAVAILABLE = "SERVICE_UNAVAILABLE",
  GATEWAY_TIMEOUT = "GATEWAY_TIMEOUT",
  AI_AGENT_ERROR = "AI_AGENT_ERROR",
  BAD_GATEWAY = "BAD_GATEWAY",
}

export class EnquiryError extends AppError {
  constructor(
    message: string,
    public errorType: EnquiryErrorType,
    statusCode: number
  ) {
    super(message, errorType, statusCode);
    this.name = "EnquiryError";
  }
}

export function mapErrorToResponse(error: unknown): { code: string; message: string; statusCode: number } {
  if (error instanceof AppError) {
    return {
      code: error.code,
      message: error.message,
      statusCode: error.statusCode,
    };
  }

  if (error instanceof Prisma.PrismaClientKnownRequestError) {
    if (error.code === "P2002") {
      return {
        code: "DUPLICATE_QA_RECORD",
        message: "Duplicate QA record already exists",
        statusCode: 409,
      };
    }

    if (error.code === "P2025") {
      return {
        code: "QA_NOT_FOUND",
        message: "QA Master record not found",
        statusCode: 404,
      };
    }
  }

  if (error instanceof Error) {
    if (error.message === "DUPLICATE_QA_RECORD") {
      return {
        code: "DUPLICATE_QA_RECORD",
        message: "A QA record with the same question and answer already exists",
        statusCode: 409,
      };
    }
    if (error.message.toLowerCase().includes("not found")){
      return {
        code: "NOT_FOUND",
        message: "Resource not found",
        statusCode: 404,
      };
    }
  }

  return {
    code: "INTERNAL_ERROR",
    message: "An unexpected error occurred",
    statusCode: 500,
  };
}
