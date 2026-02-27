/*
  Warnings:

  - You are about to drop the column `comparisonTable` on the `patent_whitespace_task_detail` table. All the data in the column will be lost.
  - Added the required column `comparisonTableData` to the `patent_whitespace_task_detail` table without a default value. This is not possible if the table is not empty.
  - Added the required column `patentNumber` to the `patent_whitespace_task_detail` table without a default value. This is not possible if the table is not empty.

*/
-- AlterTable
ALTER TABLE "patent_whitespace_task" ADD COLUMN     "totalCount" INTEGER;

-- AlterTable
ALTER TABLE "patent_whitespace_task_detail" DROP COLUMN "comparisonTable",
ADD COLUMN     "comparisonTableData" JSONB NOT NULL,
ADD COLUMN     "noveltyScore" INTEGER,
ADD COLUMN     "patentNumber" TEXT NOT NULL,
ADD COLUMN     "patentTitle" TEXT;
