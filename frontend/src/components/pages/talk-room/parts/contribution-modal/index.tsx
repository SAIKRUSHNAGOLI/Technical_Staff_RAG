import { useEffect } from 'react';
import { X, Upload, Download } from 'lucide-react';
import { Button } from './Button';

import { toast } from 'sonner';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import * as z from 'zod';

interface ContributionModalProps {
    isOpen: boolean;
    onClose: () => void;
    onSubmit: (data: { question: string, answer: string, assumption?: string, targetMaterial?: string }) => void;
    initialQuestion?: string;
    initialAnswer?: string;
    initialAssumption?: string;
    initialTargetMaterial?: string;
    isReadOnly?: boolean;
}

const contributionSchema = z.object({
    question: z.string()
        .min(10, 'Question must be at least 10 characters'),
    answer: z.string()
        .min(20, 'Answer must be at least 20 characters'),
    assumption: z.string().optional(),
    targetMaterial: z.string().optional()
});

type ContributionFormValues = z.infer<typeof contributionSchema>;

export function ContributionModal({
    isOpen,
    onClose,
    onSubmit,
    initialQuestion = '',
    initialAnswer = '',
    initialAssumption = '',
    initialTargetMaterial = '',
    isReadOnly = false
}: ContributionModalProps) {
    const mode: 'single' | 'bulk' = 'single';
    // for bulk switching, later
    // const [mode, setMode] = useState<'single' | 'bulk'>('single');

    const {
        register,
        handleSubmit,
        reset,
        watch,
        formState: { errors, isValid, isSubmitting }
    } = useForm<ContributionFormValues>({
        resolver: zodResolver(contributionSchema),
        mode: 'onChange',
        defaultValues: {
            question: initialQuestion,
            answer: initialAnswer,
            assumption: initialAssumption,
            targetMaterial: initialTargetMaterial
        }
    });

    // Character counting
    const watchedValues = watch(['question', 'answer']);
    const questionValue = watchedValues[0] || '';
    const answerValue = watchedValues[1] || '';
    const questionCount = questionValue.length;
    const answerCount = answerValue.length;

    // Reset fields when modal opens or initial values change
    useEffect(() => {
        if (isOpen) {
            reset({
                question: initialQuestion || '',
                answer: initialAnswer || '',
                assumption: initialAssumption || '',
                targetMaterial: initialTargetMaterial || ''
            });
        }
    }, [isOpen, initialQuestion, initialAnswer, initialAssumption, initialTargetMaterial, reset]);

    const onFormSubmit = async (data: ContributionFormValues) => {
        if (isReadOnly) return;
        try {
            await onSubmit({
                question: data.question,
                answer: data.answer,
                assumption: data.assumption || '',
                targetMaterial: data.targetMaterial || ''
            });
            reset();
            onClose();
        } catch (error) {
            console.error('Failed to submit contribution:', error);
            toast.error('Failed to submit contribution. Please try again.');
        }
    };

    const handleBulkUpload = (event: React.ChangeEvent<HTMLInputElement>) => {
        const file = event.target.files?.[0];
        if (!file) return;

        // TODO: Implement backend integration for bulk upload
        toast.info('Bulk upload will be implemented with backend integration');
        event.target.value = '';
    };

    const downloadTemplate = () => {
        // TODO: Implement backend endpoint for template download
        toast.info('Template download will be implemented with backend integration');
    };

    if (!isOpen) return null;

    return (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-lg shadow-xl max-w-2xl w-full max-h-[90vh] overflow-hidden flex flex-col">
                {/* Header */}
                <div className="flex items-center justify-between px-6 py-4 border-b border-gray-200">
                    <h2 className="text-xl font-semibold text-gray-900">
                        {isReadOnly ? 'Contribution Details' : initialQuestion ? 'Update Contribution' : 'Contribute to Knowledge Base'}
                    </h2>
                    <button
                        onClick={onClose}
                        className="text-gray-400 hover:text-gray-600 transition-colors"
                        aria-label="Close modal"
                    >
                        <X className="w-6 h-6" />
                    </button>
                </div>

                {/* Mode Selector - Show only when not in read-only mode */}
                {/* {!isReadOnly && (
                 <div className="px-6 py-4 bg-gray-50 border-b border-gray-200">
  <div className="flex p-1 bg-gray-200/50 rounded-xl gap-1">

    <button
      onClick={() => setMode('single')}
      className={`flex-1 flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg text-sm font-semibold transition-all duration-200 ${
        mode === 'single'
          ? 'bg-white text-blue-600 shadow-sm'
          : 'text-gray-500 hover:text-gray-700 hover:bg-gray-100/50'
      }`}
    >
      <Plus className={`w-4 h-4 ${mode === 'single' ? 'text-blue-600' : 'text-gray-400'}`} />
      Single Entry
    </button>


    <button
      onClick={() => setMode('bulk')}
      className={`flex-1 flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg text-sm font-semibold transition-all duration-200 ${
        mode === 'bulk'
          ? 'bg-white text-blue-600 shadow-sm'
          : 'text-gray-500 hover:text-gray-700 hover:bg-gray-100/50'
      }`}
    >
      <Upload className={`w-4 h-4 ${mode === 'bulk' ? 'text-blue-600' : 'text-gray-400'}`} />
      Bulk Upload
    </button>
  </div>
</div>
                )} */}

                {/* Content */}
                <div className="p-6 overflow-y-auto flex-1">
                    {mode === 'single' ? (
                        isReadOnly ? (
                            // Read-only view mode
                            <div className="space-y-6">
                                <div>
                                    <label className="block text-sm font-medium text-gray-700 mb-2">
                                        Question
                                    </label>
                                    <div className="w-full px-4 py-3 bg-gray-50 border border-gray-200 rounded-lg text-gray-800">
                                        {initialQuestion}
                                    </div>
                                </div>

                                <div>
                                    <label className="block text-sm font-medium text-gray-700 mb-2">
                                        Answer
                                    </label>
                                    <div className="w-full px-4 py-3 bg-gray-50 border border-gray-200 rounded-lg text-gray-800 min-h-[120px] whitespace-pre-wrap">
                                        {initialAnswer}
                                    </div>
                                </div>

                                {initialAssumption && (
                                    <div>
                                        <label className="block text-sm font-medium text-gray-700 mb-2">
                                            Assumption
                                        </label>
                                        <div className="w-full px-4 py-3 bg-gray-50 border border-gray-200 rounded-lg text-gray-800">
                                            {initialAssumption}
                                        </div>
                                    </div>
                                )}

                                {initialTargetMaterial && (
                                    <div>
                                        <label className="block text-sm font-medium text-gray-700 mb-2">
                                            Target Material
                                        </label>
                                        <div className="w-full px-4 py-3 bg-gray-50 border border-gray-200 rounded-lg text-gray-800">
                                            {initialTargetMaterial}
                                        </div>
                                    </div>
                                )}

                                <div className="flex justify-end pt-4 border-t">
                                    <Button type="button" variant="outline" onClick={onClose}>
                                        Close
                                    </Button>
                                </div>
                            </div>
                        ) : (
                            // Edit mode
                            <form onSubmit={handleSubmit(onFormSubmit)} className="space-y-4">
                                <div>
                                    <label htmlFor="question" className="block text-sm font-medium text-gray-700 mb-2">
                                        Question
                                    </label>
                                    <input
                                        id="question"
                                        type="text"
                                        {...register('question')}
                                        placeholder="Enter question..."
                                        className={`w-full px-4 py-2 border rounded-lg focus:outline-none focus:ring-2 transition-colors disabled:bg-gray-50 disabled:text-gray-500 ${errors.question ? 'border-red-300 focus:ring-red-200 shadow-sm shadow-red-50' :
                                            questionCount >= 10 ? 'border-blue-500 focus:ring-blue-200' : 'border-gray-300'
                                            }`}
                                        disabled={isSubmitting}
                                    />
                                    <div className="flex justify-between mt-1">
                                        <p className={`text-xs transition-colors ${questionCount >= 10 ? 'text-blue-600' : 'text-gray-500'}`}>
                                            Minimum 10 characters. Current: {questionCount}
                                        </p>
                                        {errors.question && (
                                            <p className="text-xs text-red-500 font-medium">{errors.question.message}</p>
                                        )}
                                    </div>
                                </div>

                                <div>
                                    <label htmlFor="answer" className="block text-sm font-medium text-gray-700 mb-2">
                                        Answer
                                    </label>
                                    <textarea
                                        id="answer"
                                        {...register('answer')}
                                        placeholder="Provide a detailed answer..."
                                        rows={6}
                                        className={`w-full px-4 py-2 border rounded-lg focus:outline-none focus:ring-2 resize-none transition-colors disabled:bg-gray-50 disabled:text-gray-500 ${errors.answer ? 'border-red-300 focus:ring-red-200 shadow-sm shadow-red-50' :
                                            answerCount >= 20 ? 'border-blue-500 focus:ring-blue-200' : 'border-gray-300'
                                            }`}
                                        disabled={isSubmitting}
                                    />
                                    <div className="flex justify-between mt-1">
                                        <p className={`text-xs transition-colors ${answerCount >= 20 ? 'text-blue-600' : 'text-gray-500'}`}>
                                            Minimum 20 characters. Current: {answerCount}
                                        </p>
                                        {errors.answer && (
                                            <p className="text-xs text-red-500 font-medium">{errors.answer.message}</p>
                                        )}
                                    </div>
                                </div>

                                <div>
                                    <label htmlFor="assumption" className="block text-sm font-medium text-gray-700 mb-2">
                                        Assumption (Optional)
                                    </label>
                                    <input
                                        id="assumption"
                                        type="text"
                                        {...register('assumption')}
                                        placeholder="Any assumptions made..."
                                        className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-gray-50 disabled:text-gray-500"
                                        disabled={isSubmitting}
                                    />
                                </div>

                                <div>
                                    <label htmlFor="targetMaterial" className="block text-sm font-medium text-gray-700 mb-2">
                                        Target Material (Optional)
                                    </label>
                                    <input
                                        id="targetMaterial"
                                        type="text"
                                        {...register('targetMaterial')}
                                        placeholder="Specific materials..."
                                        className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-gray-50 disabled:text-gray-500"
                                        disabled={isSubmitting}
                                    />
                                </div>

                                <div className="flex justify-end gap-3 pt-4 border-t mt-4 pb-2">
                                    <Button type="button" variant="outline" onClick={onClose} disabled={isSubmitting}>
                                        Cancel
                                    </Button>
                                    <Button type="submit" disabled={!isValid || isSubmitting}>
                                        {isSubmitting ? 'Saving...' : `${initialQuestion ? 'Update' : 'Add'} Contribution`}
                                    </Button>
                                </div>
                            </form>
                        )
                    ) : (
                        <div className="space-y-4">
                            <div className="text-center py-8">
                                <Upload className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                                <h3 className="text-lg font-medium text-gray-900 mb-2">Upload Excel File</h3>
                                <p className="text-sm text-gray-600 mb-6">
                                    Upload an Excel file with your contributions. The file should have two columns: "Question" and "Answer".
                                </p>

                                <div className="flex items-center justify-center gap-3">
                                    <button
                                        onClick={downloadTemplate}
                                        className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
                                    >
                                        <Download className="w-4 h-4" />
                                        Download Template
                                    </button>

                                    <label>
                                        <input
                                            type="file"
                                            accept=".xlsx,.xls"
                                            onChange={handleBulkUpload}
                                            className="hidden"
                                        />
                                        <span className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 transition-colors cursor-pointer">
                                            <Upload className="w-4 h-4" />
                                            Choose File
                                        </span>
                                    </label>
                                </div>
                            </div>

                            <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
                                <h4 className="text-sm font-medium text-blue-900 mb-2">Excel File Format</h4>
                                <div className="text-sm text-blue-800 space-y-1">
                                    <p>• Column A: <strong>Question</strong></p>
                                    <p>• Column B: <strong>Answer</strong></p>
                                    <p className="text-xs text-blue-600 mt-2">Make sure your first row contains these exact column headers.</p>
                                </div>
                            </div>

                            <div className="flex justify-end pt-4">
                                <Button type="button" variant="outline" onClick={onClose}>
                                    Close
                                </Button>
                            </div>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
