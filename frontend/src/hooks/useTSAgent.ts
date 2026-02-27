import { useState, useEffect } from 'react';
import { toast } from 'sonner';
import { QAApi, QAMaster } from '@/apis/qaApi';

export interface QAPair {
    id: string;
    question: string;
    answer: string;
    createdAt: Date;
    category: string;
    isContribution?: boolean;
    contributedBy?: string;
    assumption?: string | null;
    targetMaterial?: string | null;
}

export const useTSAgent = () => {
    const [qaDatabase, setQaDatabase] = useState<QAPair[]>([]);
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);

    // Fetch contributions from API on mount
    useEffect(() => {
        fetchContributions();
    }, []);

    const fetchContributions = async (search?: string) => {
        try {
            setIsLoading(true);
            setError(null);

            // Paginate through all results to ensure complete dataset is fetched
            const pageSize = 100;
            let allItems: QAMaster[] = [];
            let currentPage = 1;
            let hasMore = true;

            while (hasMore) {
                const response = await QAApi.getQAList({ page: currentPage, pageSize, search });

                if (response.data && response.data.length > 0) {
                    allItems = [...allItems, ...response.data];
                    // Check if we've fetched all items based on total count
                    if (allItems.length >= response.total) {
                        hasMore = false;
                    } else {
                        currentPage += 1;
                    }
                } else {
                    hasMore = false;
                }
            }

            // Map API response to QAPair format
            const mappedData: QAPair[] = allItems.map((item: QAMaster) => ({
                id: item.id,
                question: item.question,
                answer: item.answer,
                createdAt: new Date(item.createdAt),
                category: item.category,
                isContribution: true,
                contributedBy: item.createdBy || undefined,
                assumption: item.assumption ?? null,
                targetMaterial: item.targetMaterial ?? null,
            }));

            setQaDatabase(mappedData);
        } catch (err) {
            console.error('Failed to fetch Q&A contributions:', err);
            setError('Failed to load contributions');
            toast.error('Failed to load contributions');
        } finally {
            setIsLoading(false);
        }
    };

    const findBestMatch = (userQuestion: string): QAPair | null => {
        if (!userQuestion.trim()) return null;

        const normalizedQuestion = userQuestion.toLowerCase().trim();

        // Try exact match first
        let bestMatch = qaDatabase.find(
            qa => qa.question.toLowerCase().trim() === normalizedQuestion
        );

        if (bestMatch) return bestMatch;

        // Try partial match
        bestMatch = qaDatabase.find(
            qa => qa.question.toLowerCase().includes(normalizedQuestion) ||
                normalizedQuestion.includes(qa.question.toLowerCase())
        );

        if (bestMatch) return bestMatch;

        // Try word matching
        const userWords = normalizedQuestion.split(' ').filter(w => w.length > 2);
        if (userWords.length === 0) return null;

        let maxScore = 0;

        qaDatabase.forEach(qa => {
            const qaWords = qa.question.toLowerCase().split(' ').filter(w => w.length > 2);
            const matches = userWords.filter(word => qaWords.some(qw => qw.includes(word) || word.includes(qw)));
            const score = matches.length / userWords.length;

            if (score > maxScore && score > 0.3) {
                maxScore = score;
                bestMatch = qa;
            }
        });

        return bestMatch || null;
    };

    const addContribution = async (data: {
        question: string;
        answer: string;
        category?: string;
        assumption?: string;
        targetMaterial?: string;
    }) => {
        const { question, answer, category = 'string', assumption, targetMaterial } = data;
        try {
            console.log('Adding contribution:', { question, answer, assumption, targetMaterial });
            setIsLoading(true);
            const newQA = await QAApi.createQA({
                question,
                answer,
                source: 'MANUAL',
                category,
                assumption,
                targetMaterial,
            });

            // Add to local state
            const mappedQA: QAPair = {
                id: newQA.id,
                question: newQA.question,
                answer: newQA.answer,
                createdAt: new Date(newQA.createdAt),
                category: newQA.category,
                isContribution: true,
                contributedBy: newQA.createdBy || undefined,
                assumption: newQA.assumption ?? null,
                targetMaterial: newQA.targetMaterial ?? null,
            };

            setQaDatabase(prev => [mappedQA, ...prev]);
            toast.success('Q&A pair added successfully!');
        } catch (err) {
            console.error('Failed to add contribution:', err);
            toast.error('Failed to add contribution');
        } finally {
            setIsLoading(false);
        }
    };

    const deleteContribution = async (id: string) => {
        try {
            setIsLoading(true);
            await QAApi.deleteQA(id);

            // Remove from local state
            setQaDatabase(prev => prev.filter(qa => qa.id !== id));
            toast.success('Contribution deleted successfully!');
        } catch (err) {
            console.error('Failed to delete contribution:', err);
            toast.error('Failed to delete contribution');
        } finally {
            setIsLoading(false);
        }
    };

    const updateContribution = async (id: string, data: {
        question: string;
        answer: string;
        category?: string;
        assumption?: string;
        targetMaterial?: string;
    }) => {
        const { question, answer, category = 'string', assumption, targetMaterial } = data;
        try {
            setIsLoading(true);
            const updatedQA = await QAApi.updateQA(id, {
                question,
                answer,
                category,
                assumption,
                targetMaterial,
            });

            // Update local state
            setQaDatabase(prev => prev.map(qa =>
                qa.id === id ? {
                    ...qa,
                    question: updatedQA.question,
                    answer: updatedQA.answer,
                    category: updatedQA.category,
                    assumption: updatedQA.assumption ?? null,
                    targetMaterial: updatedQA.targetMaterial ?? null,
                } : qa
            ));

            toast.success('Contribution updated successfully!');
        } catch (err) {
            console.error('Failed to update contribution:', err);
            toast.error('Failed to update contribution');
        } finally {
            setIsLoading(false);
        }
    };

    return {
        qaDatabase,
        isLoading,
        error,
        findBestMatch,
        addContribution,
        deleteContribution,
        updateContribution,
        refreshContributions: fetchContributions,
    };
};
