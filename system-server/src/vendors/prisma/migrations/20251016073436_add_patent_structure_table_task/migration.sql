-- CreateEnum
CREATE TYPE "PatentStructureTableStatus" AS ENUM ('PROCESSING', 'COMPLETED', 'ERROR');

-- AlterEnum
ALTER TYPE "AIAgentType" ADD VALUE 'PATENT_STRUCTURE_TABLE';

-- CreateTable
CREATE TABLE "patent_structure_table_task" (
    "patentStructureTableTaskId" TEXT NOT NULL,
    "threadId" TEXT NOT NULL,
    "userId" TEXT NOT NULL,
    "taskId" TEXT NOT NULL,
    "filename" TEXT NOT NULL,
    "fileSizeBytes" INTEGER NOT NULL,
    "status" "PatentStructureTableStatus" NOT NULL DEFAULT 'PROCESSING',
    "patentNumber" TEXT,
    "title" TEXT,
    "claims" JSONB,
    "summary" TEXT,
    "errorMessage" TEXT,
    "errorDetails" TEXT,
    "processingTimeMs" INTEGER,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "patent_structure_table_task_pkey" PRIMARY KEY ("patentStructureTableTaskId")
);

-- CreateIndex
CREATE UNIQUE INDEX "patent_structure_table_task_taskId_key" ON "patent_structure_table_task"("taskId");

-- CreateIndex
CREATE INDEX "patent_structure_table_task_threadId_idx" ON "patent_structure_table_task"("threadId");

-- CreateIndex
CREATE INDEX "patent_structure_table_task_userId_idx" ON "patent_structure_table_task"("userId");

-- CreateIndex
CREATE INDEX "patent_structure_table_task_status_idx" ON "patent_structure_table_task"("status");

-- AddForeignKey
ALTER TABLE "patent_structure_table_task" ADD CONSTRAINT "patent_structure_table_task_threadId_fkey" FOREIGN KEY ("threadId") REFERENCES "thread"("threadId") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "patent_structure_table_task" ADD CONSTRAINT "patent_structure_table_task_userId_fkey" FOREIGN KEY ("userId") REFERENCES "user"("user_id") ON DELETE CASCADE ON UPDATE CASCADE;
