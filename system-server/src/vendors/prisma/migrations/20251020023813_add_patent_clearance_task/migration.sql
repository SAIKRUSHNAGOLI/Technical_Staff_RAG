-- CreateEnum
CREATE TYPE "PatentClearanceStatus" AS ENUM ('PROCESSING', 'COMPLETED', 'ERROR');

-- AlterEnum
ALTER TYPE "AIAgentType" ADD VALUE 'PATENT_CLEARANCE';

-- CreateTable
CREATE TABLE "patent_clearance_task" (
    "patentClearanceTaskId" TEXT NOT NULL,
    "threadId" TEXT NOT NULL,
    "userId" TEXT NOT NULL,
    "taskId" TEXT NOT NULL,
    "inventionClaims" TEXT NOT NULL,
    "targetPatentNumbers" TEXT[],
    "csvFileName" TEXT,
    "status" "PatentClearanceStatus" NOT NULL DEFAULT 'PROCESSING',
    "csvContent" TEXT,
    "totalPatents" INTEGER,
    "highRiskCount" INTEGER,
    "analysisResults" JSONB,
    "errorMessage" TEXT,
    "errorDetails" TEXT,
    "processingTimeMs" INTEGER,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "patent_clearance_task_pkey" PRIMARY KEY ("patentClearanceTaskId")
);

-- CreateIndex
CREATE UNIQUE INDEX "patent_clearance_task_taskId_key" ON "patent_clearance_task"("taskId");

-- CreateIndex
CREATE INDEX "patent_clearance_task_threadId_idx" ON "patent_clearance_task"("threadId");

-- CreateIndex
CREATE INDEX "patent_clearance_task_userId_idx" ON "patent_clearance_task"("userId");

-- CreateIndex
CREATE INDEX "patent_clearance_task_status_idx" ON "patent_clearance_task"("status");

-- AddForeignKey
ALTER TABLE "patent_clearance_task" ADD CONSTRAINT "patent_clearance_task_threadId_fkey" FOREIGN KEY ("threadId") REFERENCES "thread"("threadId") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "patent_clearance_task" ADD CONSTRAINT "patent_clearance_task_userId_fkey" FOREIGN KEY ("userId") REFERENCES "user"("user_id") ON DELETE CASCADE ON UPDATE CASCADE;
