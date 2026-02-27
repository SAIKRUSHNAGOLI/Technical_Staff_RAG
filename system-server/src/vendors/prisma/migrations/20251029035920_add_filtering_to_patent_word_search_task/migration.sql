-- AlterTable
ALTER TABLE "patent_word_search_task"
  ADD COLUMN     "claim_date_from" TIMESTAMP(3),
  ADD COLUMN     "claim_date_to" TIMESTAMP(3),
  ADD COLUMN     "stage" TEXT;
