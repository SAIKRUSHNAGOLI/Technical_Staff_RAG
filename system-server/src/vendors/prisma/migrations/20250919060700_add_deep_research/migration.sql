-- CreateEnum
CREATE TYPE "DeepResearchTaskStatus" AS ENUM ('PENDING', 'RUNNING', 'COMPLETED', 'FAILED', 'CANCELLED');

-- CreateEnum
CREATE TYPE "DeepResearchPhase" AS ENUM ('INITIALIZATION', 'HEARING', 'INSTRUCTION', 'RESEARCH', 'COMPLETED', 'ERROR');

-- CreateEnum
CREATE TYPE "DeepResearchAgentType" AS ENUM ('HEARING_AGENT', 'INSTRUCTION_AGENT', 'RESEARCH_AGENT');

-- CreateTable
CREATE TABLE "deep_research_task" (
    "deepResearchTaskId" TEXT NOT NULL,
    "threadId" TEXT NOT NULL,
    "taskId" TEXT NOT NULL,
    "originalQuery" TEXT NOT NULL,
    "researchType" TEXT NOT NULL DEFAULT 'comprehensive',
    "status" "DeepResearchTaskStatus" NOT NULL DEFAULT 'PENDING',
    "currentPhase" "DeepResearchPhase" NOT NULL DEFAULT 'INITIALIZATION',
    "hearingResult" TEXT,
    "instructionResult" TEXT,
    "researchResult" TEXT,
    "finalReport" TEXT,
    "errorMessage" TEXT,
    "errorDetails" TEXT,
    "processingTimeSeconds" INTEGER,
    "confidenceScore" DOUBLE PRECISION,
    "startedAt" TIMESTAMP(3),
    "endedAt" TIMESTAMP(3),
    "failedAt" TIMESTAMP(3),
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "deep_research_task_pkey" PRIMARY KEY ("deepResearchTaskId")
);

-- CreateTable
CREATE TABLE "deep_research_progress" (
    "deepResearchProgressId" TEXT NOT NULL,
    "deepResearchTaskId" TEXT NOT NULL,
    "threadId" TEXT NOT NULL,
    "phase" "DeepResearchPhase" NOT NULL,
    "message" TEXT NOT NULL,
    "progressPercentage" INTEGER NOT NULL DEFAULT 0,
    "taskId" TEXT,
    "result" TEXT,
    "errorMessage" TEXT,
    "errorDetails" TEXT,
    "webSourceUrl" TEXT,
    "webSourceTitle" TEXT,
    "webSourceDescription" TEXT,
    "webSourceImageUrl" TEXT,
    "relevanceScore" DOUBLE PRECISION,
    "processingDurationMs" INTEGER,
    "agentType" "DeepResearchAgentType",
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "deep_research_progress_pkey" PRIMARY KEY ("deepResearchProgressId")
);

-- CreateTable
CREATE TABLE "deep_research_agent" (
    "deepResearchAgentId" TEXT NOT NULL,
    "deepResearchTaskId" TEXT NOT NULL,
    "threadId" TEXT NOT NULL,
    "agentType" "DeepResearchAgentType" NOT NULL,
    "phase" "DeepResearchPhase" NOT NULL,
    "executionOrder" INTEGER NOT NULL,
    "systemPrompt" TEXT,
    "userPrompt" TEXT NOT NULL,
    "agentResponse" TEXT,
    "executionTimeMs" INTEGER,
    "tokenUsageInput" INTEGER,
    "tokenUsageOutput" INTEGER,
    "modelName" TEXT,
    "status" TEXT NOT NULL DEFAULT 'pending',
    "errorMessage" TEXT,
    "startedAt" TIMESTAMP(3),
    "completedAt" TIMESTAMP(3),
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "deep_research_agent_pkey" PRIMARY KEY ("deepResearchAgentId")
);

-- CreateTable
CREATE TABLE "deep_research_source" (
    "deepResearchSourceId" TEXT NOT NULL,
    "deepResearchTaskId" TEXT NOT NULL,
    "threadId" TEXT NOT NULL,
    "sourceType" TEXT NOT NULL,
    "sourceUrl" TEXT,
    "sourceTitle" TEXT NOT NULL,
    "sourceDescription" TEXT,
    "sourceContent" TEXT,
    "relevanceScore" DOUBLE PRECISION,
    "credibilityScore" DOUBLE PRECISION,
    "freshnessScore" DOUBLE PRECISION,
    "searchQuery" TEXT,
    "extractionMethod" TEXT,
    "language" TEXT,
    "publishedDate" TIMESTAMP(3),
    "accessedDate" TIMESTAMP(3),
    "fileSizeBytes" INTEGER,
    "contentHash" TEXT,
    "imageUrl" TEXT,
    "thumbnailUrl" TEXT,
    "mediaType" TEXT,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "deep_research_source_pkey" PRIMARY KEY ("deepResearchSourceId")
);

-- CreateIndex
CREATE UNIQUE INDEX "deep_research_task_threadId_key" ON "deep_research_task"("threadId");

-- CreateIndex
CREATE UNIQUE INDEX "deep_research_task_taskId_key" ON "deep_research_task"("taskId");

-- AddForeignKey
ALTER TABLE "deep_research_task" ADD CONSTRAINT "deep_research_task_threadId_fkey" FOREIGN KEY ("threadId") REFERENCES "thread"("threadId") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "deep_research_progress" ADD CONSTRAINT "deep_research_progress_deepResearchTaskId_fkey" FOREIGN KEY ("deepResearchTaskId") REFERENCES "deep_research_task"("deepResearchTaskId") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "deep_research_agent" ADD CONSTRAINT "deep_research_agent_deepResearchTaskId_fkey" FOREIGN KEY ("deepResearchTaskId") REFERENCES "deep_research_task"("deepResearchTaskId") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "deep_research_source" ADD CONSTRAINT "deep_research_source_deepResearchTaskId_fkey" FOREIGN KEY ("deepResearchTaskId") REFERENCES "deep_research_task"("deepResearchTaskId") ON DELETE RESTRICT ON UPDATE CASCADE;
