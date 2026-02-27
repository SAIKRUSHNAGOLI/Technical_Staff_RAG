/*
  Warnings:

  - The values [DEEP_RESEARCH] on the enum `AIAgentType` will be removed. If these variants are still used in the database, this will fail.
  - The values [MARKET_DEEP_RESEARCH] on the enum `AiAgentMode` will be removed. If these variants are still used in the database, this will fail.
  - You are about to drop the `deep_research_agent` table. If the table is not empty, all the data it contains will be lost.
  - You are about to drop the `deep_research_progress` table. If the table is not empty, all the data it contains will be lost.
  - You are about to drop the `deep_research_source` table. If the table is not empty, all the data it contains will be lost.
  - You are about to drop the `deep_research_task` table. If the table is not empty, all the data it contains will be lost.

*/
-- CreateEnum
CREATE TYPE "KeywordClearanceStatus" AS ENUM ('PROCESSING', 'COMPLETED', 'ERROR');

-- AlterEnum
BEGIN;
CREATE TYPE "AIAgentType_new" AS ENUM ('CHAT_AI', 'PATENT_SEARCH', 'PATENT_WORD_SEARCH', 'PATENT_STRUCTURE_TABLE', 'PATENT_CLEARANCE', 'PATENT_WHITESPACE', 'KEYWORD_CLEARANCE');
ALTER TABLE "public"."message" ALTER COLUMN "agentType" DROP DEFAULT;
ALTER TABLE "public"."thread" ALTER COLUMN "defaultAgentType" DROP DEFAULT;
ALTER TABLE "thread" ALTER COLUMN "defaultAgentType" TYPE "AIAgentType_new" USING ("defaultAgentType"::text::"AIAgentType_new");
ALTER TABLE "message" ALTER COLUMN "agentType" TYPE "AIAgentType_new" USING ("agentType"::text::"AIAgentType_new");
ALTER TYPE "AIAgentType" RENAME TO "AIAgentType_old";
ALTER TYPE "AIAgentType_new" RENAME TO "AIAgentType";
DROP TYPE "public"."AIAgentType_old";
ALTER TABLE "message" ALTER COLUMN "agentType" SET DEFAULT 'CHAT_AI';
ALTER TABLE "thread" ALTER COLUMN "defaultAgentType" SET DEFAULT 'CHAT_AI';
COMMIT;

-- AlterEnum
BEGIN;
CREATE TYPE "AiAgentMode_new" AS ENUM ('NORMAL', 'PATENT_SEARCH');
ALTER TABLE "public"."thread" ALTER COLUMN "mode" DROP DEFAULT;
ALTER TABLE "thread" ALTER COLUMN "mode" TYPE "AiAgentMode_new" USING ("mode"::text::"AiAgentMode_new");
ALTER TYPE "AiAgentMode" RENAME TO "AiAgentMode_old";
ALTER TYPE "AiAgentMode_new" RENAME TO "AiAgentMode";
DROP TYPE "public"."AiAgentMode_old";
ALTER TABLE "thread" ALTER COLUMN "mode" SET DEFAULT 'NORMAL';
COMMIT;

-- DropForeignKey
ALTER TABLE "deep_research_agent" DROP CONSTRAINT "deep_research_agent_deepResearchTaskId_fkey";

-- DropForeignKey
ALTER TABLE "deep_research_progress" DROP CONSTRAINT "deep_research_progress_deepResearchTaskId_fkey";

-- DropForeignKey
ALTER TABLE "deep_research_source" DROP CONSTRAINT "deep_research_source_deepResearchTaskId_fkey";

-- DropForeignKey
ALTER TABLE "deep_research_task" DROP CONSTRAINT "deep_research_task_threadId_fkey";

-- DropTable
DROP TABLE "deep_research_agent";

-- DropTable
DROP TABLE "deep_research_progress";

-- DropTable
DROP TABLE "deep_research_source";

-- DropTable
DROP TABLE "deep_research_task";

-- DropEnum
DROP TYPE "DeepResearchAgentType";

-- DropEnum
DROP TYPE "DeepResearchPhase";

-- DropEnum
DROP TYPE "DeepResearchTaskStatus";

-- CreateTable
CREATE TABLE "keyword_clearance_task" (
    "keywordClearanceTaskId" TEXT NOT NULL,
    "threadId" TEXT NOT NULL,
    "userId" TEXT NOT NULL,
    "taskId" TEXT NOT NULL,
    "keywords" JSONB NOT NULL,
    "targetPatentNumbers" TEXT[],
    "csvFileName" TEXT,
    "status" "KeywordClearanceStatus" NOT NULL DEFAULT 'PROCESSING',
    "summaryTable" JSONB,
    "claimEvaluations" JSONB,
    "totalPatents" INTEGER,
    "matchCount" INTEGER,
    "uncertainCount" INTEGER,
    "mismatchCount" INTEGER,
    "errorMessage" TEXT,
    "errorDetails" TEXT,
    "processingTimeMs" INTEGER,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "keyword_clearance_task_pkey" PRIMARY KEY ("keywordClearanceTaskId")
);

-- CreateIndex
CREATE UNIQUE INDEX "keyword_clearance_task_taskId_key" ON "keyword_clearance_task"("taskId");

-- CreateIndex
CREATE INDEX "keyword_clearance_task_threadId_idx" ON "keyword_clearance_task"("threadId");

-- CreateIndex
CREATE INDEX "keyword_clearance_task_userId_idx" ON "keyword_clearance_task"("userId");

-- CreateIndex
CREATE INDEX "keyword_clearance_task_status_idx" ON "keyword_clearance_task"("status");

-- AddForeignKey
ALTER TABLE "keyword_clearance_task" ADD CONSTRAINT "keyword_clearance_task_threadId_fkey" FOREIGN KEY ("threadId") REFERENCES "thread"("threadId") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "keyword_clearance_task" ADD CONSTRAINT "keyword_clearance_task_userId_fkey" FOREIGN KEY ("userId") REFERENCES "user"("user_id") ON DELETE CASCADE ON UPDATE CASCADE;
