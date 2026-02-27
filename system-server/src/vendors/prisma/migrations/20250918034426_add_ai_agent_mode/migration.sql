-- CreateEnum
CREATE TYPE "AiAgentMode" AS ENUM ('NORMAL', 'MARKET_DEEP_RESEARCH');

-- AlterTable
ALTER TABLE "thread" ADD COLUMN     "mode" "AiAgentMode" NOT NULL DEFAULT 'NORMAL';
