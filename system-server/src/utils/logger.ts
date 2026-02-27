import type { Context } from "hono";

type LogLevel = "info" | "warn" | "error" | "debug";

export interface LogContext {
  correlationId?: string;
  userId?: string;
  method?: string;
  path?: string;
  service?: string;
  function?: string;
  [key: string]: unknown;
}

class Logger {
  private log(level: LogLevel, message: string, context?: LogContext): void {
    const timestamp = new Date().toISOString();
    const logEntry = {
      timestamp,
      level,
      message,
      context,
    };

    let logString: string;
    try {
      logString = JSON.stringify(logEntry);
    } catch {
      logString = JSON.stringify({
        timestamp,
        level,
        message,
        serializationError: "Failed to serialize log context",
      });
    }

    switch (level) {
      case "error":
        console.error(logString);
        break;
      case "warn":
        console.warn(logString);
        break;
      case "debug":
        console.debug(logString);
        break;
      default:
        console.log(logString);
    }
  }

  info(message: string, context?: LogContext): void {
    this.log("info", message, context);
  }

  warn(message: string, context?: LogContext): void {
    this.log("warn", message, context);
  }

  error(message: string, error?: Error | unknown, context?: LogContext): void {
    if (error === undefined) {
      this.log("error", message, context);
      return;
    }

    const stack = error instanceof Error ? error.stack : undefined;
    const location = stack ? this.parseStackTrace(stack) : undefined;

    const errorContext = {
      ...context,
      what: error instanceof Error ? error.message : String(error),
      where: location,
      errorType: error instanceof Error ? error.name : "UnknownError",
      stackTrace: stack,
    };
    this.log("error", message, errorContext);
  }
  debug(message: string, context?: LogContext): void {
    if (process.env.NODE_ENV === "development" || process.env.LOG_LEVEL === "debug") {
      this.log("debug", message, context);
    }
  }

  private parseStackTrace(stack: string): { file: string; line: number; column: number; functionName?: string } | undefined {
    const lines = stack.split("\n");
    const relevantLine = lines.find(line =>
      (line.includes(".ts") || line.includes(".js")) &&
      !line.includes("node_modules") &&
      !line.includes("logger.ts") &&
      !line.includes("logger.js")
    );

    if (!relevantLine) return undefined;

    // Try to match "at FunctionName (File:Line:Col)"
    const matchWithFunction = relevantLine.match(/at\s+(.+)\s+\((.+):(\d+):(\d+)\)/);
    if (matchWithFunction) {
      return {
        functionName: matchWithFunction[1],
        file: matchWithFunction[2].split(/[/\\]/).pop() || matchWithFunction[2],
        line: parseInt(matchWithFunction[3], 10),
        column: parseInt(matchWithFunction[4], 10),
      };
    }

    // Try to match "at File:Line:Col"
    const matchWithoutFunction = relevantLine.match(/at\s+(.+):(\d+):(\d+)/);
    if (matchWithoutFunction) {
      return {
        file: matchWithoutFunction[1].split(/[/\\]/).pop() || matchWithoutFunction[1],
        line: parseInt(matchWithoutFunction[2], 10),
        column: parseInt(matchWithoutFunction[3], 10),
      };
    }

    return undefined;
  }
}

export const logger = new Logger();

export function getRequestContext(c: Context): LogContext {
  let correlationId = c.get("correlationId") as string | undefined;
  if (!correlationId) {
    correlationId = c.req.header("x-correlation-id") || crypto.randomUUID();
    c.set("correlationId", correlationId);
  }
  return {
    correlationId,
    userId: c.get("userId"),
    method: c.req.method,
    path: c.req.path,
  };
}
