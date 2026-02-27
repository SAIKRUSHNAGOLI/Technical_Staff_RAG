-- CreateTable
CREATE TABLE "patent_clearance_task_detail" (
    "patentClearanceTaskDetailId" TEXT NOT NULL,
    "patentClearanceTaskId" TEXT NOT NULL,
    "comparisonId" TEXT NOT NULL,
    "patentNumber" TEXT NOT NULL,
    "patentTitle" TEXT NOT NULL,
    "infringementScore" INTEGER NOT NULL,
    "summary" TEXT NOT NULL,
    "googlePatentsUrl" TEXT,
    "claimDetails" JSONB NOT NULL,
    "overallJudgment" TEXT NOT NULL,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "patent_clearance_task_detail_pkey" PRIMARY KEY ("patentClearanceTaskDetailId")
);

-- CreateIndex
CREATE UNIQUE INDEX "patent_clearance_task_detail_comparisonId_key" ON "patent_clearance_task_detail"("comparisonId");

-- CreateIndex
CREATE INDEX "patent_clearance_task_detail_patentClearanceTaskId_idx" ON "patent_clearance_task_detail"("patentClearanceTaskId");

-- CreateIndex
CREATE INDEX "patent_clearance_task_detail_comparisonId_idx" ON "patent_clearance_task_detail"("comparisonId");

-- CreateIndex
CREATE INDEX "patent_clearance_task_detail_patentNumber_idx" ON "patent_clearance_task_detail"("patentNumber");

-- AddForeignKey
ALTER TABLE "patent_clearance_task_detail" ADD CONSTRAINT "patent_clearance_task_detail_patentClearanceTaskId_fkey" FOREIGN KEY ("patentClearanceTaskId") REFERENCES "patent_clearance_task"("patentClearanceTaskId") ON DELETE CASCADE ON UPDATE CASCADE;
