import { useState, useEffect, useCallback } from "react";
import { BasicLayout } from "@/components/layouts/basic-layout";
import { Button } from "@/components/shared/ui-elements/button";
import { Input } from "@/components/shared/ui-elements/input";
import {
    Search,
    Plus,
    Edit2,
    Trash2,
    ArrowLeft,
    Filter,
    ChevronLeft,
    ChevronRight,
    Eye
} from "lucide-react";
import { useNavigate, useSearchParams, useParams } from "react-router";
import { useUser } from "@/stores/user";
import { QAApi, QAMaster } from "@/apis/qaApi";
import { toast } from "sonner";
import { format } from "date-fns";
import { ContributionModal } from "@/components/pages/talk-room/parts/contribution-modal";
import { useDebounce } from "@/hooks/useDebounce";

export const ContributionsPage = () => {
    const { user } = useUser();
    const navigate = useNavigate();
    const [searchParams, setSearchParams] = useSearchParams();
    const { userId: pathUserId } = useParams<{ userId?: string }>();
    
    const [contributions, setContributions] = useState<QAMaster[]>([]);
    const [total, setTotal] = useState(0);
    const [isLoading, setIsLoading] = useState(true); // Start with loading true
    const [deleteModalOpen, setDeleteModalOpen] = useState(false);
    const [contributionToDelete, setContributionToDelete] = useState<string | null>(null);

    // Get state from URL params
    const page = parseInt(searchParams.get('page') || '1');
    const search = searchParams.get('search') || '';
    const filterMode = (searchParams.get('filter') as "all" | "my") || "all";
    const userId = pathUserId || user?.userId; // Get userId from path or current user
    const pageSize = 10;

    // Debounce search to avoid too many API calls
    const debouncedSearch = useDebounce(search, 500);

    // Navigate to user-specific contributions when user loads
    useEffect(() => {
        if (user?.userId && !pathUserId) {
            navigate(`/contributions/${user.userId}`, { replace: true });
        }
    }, [user, pathUserId, navigate]);

    // Modal state
    const [isModalOpen, setIsModalOpen] = useState(false);
    const [editingContribution, setEditingContribution] = useState<QAMaster | null>(null);
    const [isViewOnly, setIsViewOnly] = useState(false);

    // Update URL params
    const updateParams = (newParams: { page?: number; search?: string; filter?: string }) => {
        const params = new URLSearchParams(searchParams);
        
        if (newParams.page !== undefined) {
            if (newParams.page > 1) {
                params.set('page', newParams.page.toString());
            } else {
                params.delete('page');
            }
        }
        
        if (newParams.search !== undefined) {
            if (newParams.search) {
                params.set('search', newParams.search);
            } else {
                params.delete('search');
            }
        }
        
        if (newParams.filter !== undefined) {
            if (newParams.filter !== 'all') {
                params.set('filter', newParams.filter);
            } else {
                params.delete('filter');
            }
        }
        
        setSearchParams(params, { replace: true });
    };

    const fetchContributions = useCallback(async () => {
        try {
            setIsLoading(true);
            const res = await QAApi.getQAList({
                page,
                pageSize,
                search: debouncedSearch || undefined,
                userId: filterMode === "my" ? (user?.userId || userId) : undefined
            });
            setContributions(res.data);
            setTotal(res.total);
        } catch (err) {
            console.error("Failed to fetch contributions:", err);
            toast.error("Failed to load contributions");
        } finally {
            setIsLoading(false);
        }
    }, [page, pageSize, debouncedSearch, filterMode, user, userId]);

    // Fetch data when dependencies change
    useEffect(() => {
        fetchContributions();
    }, [fetchContributions]);

    const handleDelete = (id: string) => {
        setContributionToDelete(id);
        setDeleteModalOpen(true);
    };

    const confirmDelete = async () => {
        if (!contributionToDelete) return;

        try {
            await QAApi.deleteQA(contributionToDelete);
            toast.success("Contribution deleted");
            fetchContributions();
            setDeleteModalOpen(false);
            setContributionToDelete(null);
        } catch (err) {
            console.error("Failed to delete contribution:", err);
            toast.error("Failed to delete contribution");
        }
    };

    const cancelDelete = () => {
        setDeleteModalOpen(false);
        setContributionToDelete(null);
    };

    const handleEdit = (contribution: QAMaster) => {
        setEditingContribution(contribution);
        setIsViewOnly(false);
        setIsModalOpen(true);
    };

    const handleView = (contribution: QAMaster) => {
        setEditingContribution(contribution);
        setIsViewOnly(true);
        setIsModalOpen(true);
    };
    const DEFAULT_CATEGORY = "general";
    const handleSubmit = async (data: { question: string, answer: string, assumption?: string, targetMaterial?: string }) => {
        const { question, answer, assumption, targetMaterial } = data;
        try {
            if (editingContribution) {
                await QAApi.updateQA(editingContribution.id, {
                    question,
                    answer,
                    category: editingContribution.category || DEFAULT_CATEGORY,
                    assumption,
                    targetMaterial,
                });
                toast.success("Contribution updated");
            } else {
                await QAApi.createQA({
                    question,
                    answer,
                    source: "MANUAL",
                    category: DEFAULT_CATEGORY,
                    assumption,
                    targetMaterial,
                });
                toast.success("Contribution added");
            }
            setIsModalOpen(false);
            setEditingContribution(null);
            fetchContributions();
        } catch (err) {
            console.error("Failed to save contribution:", err);
            toast.error("Failed to save contribution");
        }
    };

    const totalPages = Math.ceil(total / pageSize);

    return (
        <BasicLayout>
            <div className="flex-1 flex flex-col h-full bg-gray-50 overflow-hidden">
                {/* Header */}
                <div className="bg-white border-b px-8 py-6">
                    <div className="flex items-center justify-between mb-6">
                        <div className="flex items-center gap-4">
                            <Button
                                variant="ghost"
                                size="icon"
                                onClick={() => navigate(-1)}
                                className="rounded-full"
                            >
                                <ArrowLeft className="w-5 h-5" />
                            </Button>
                            <div>
                                <h1 className="text-2xl font-bold text-gray-900">Knowledge Base Contributions</h1>
                                <p className="text-sm text-gray-500 mt-1">Manage and edit your Q&A contributions here.</p>
                            </div>
                        </div>
                        <Button onClick={() => {
                            setEditingContribution(null);
                            setIsViewOnly(false);
                            setIsModalOpen(true);
                        }} className="flex items-center gap-2">
                            <Plus className="w-4 h-4" />
                            New Contribution
                        </Button>
                    </div>

                    <div className="flex flex-col md:flex-row gap-4 items-center justify-between">
                        <div className="relative w-full md:w-96">
                            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                            <Input
                                placeholder="Search by question or answer..."
                                value={search}
                                onChange={(e) => {
                                    updateParams({ search: e.target.value, page: 1 });
                                }}
                                className="pl-10"
                            />
                        </div>

                        <div className="flex items-center bg-gray-100 p-1 rounded-lg">
                            <button
                                onClick={() => {
                                    updateParams({ filter: "all", page: 1 });
                                }}
                                className={`px-4 py-1.5 text-sm font-medium rounded-md transition-all ${filterMode === "all"
                                    ? "bg-white text-blue-600 shadow-sm"
                                    : "text-gray-500 hover:text-gray-700"
                                    }`}
                            >
                                All Contributions
                            </button>
                            <button
                                onClick={() => {
                                    updateParams({ filter: "my", page: 1 });
                                }}
                                className={`px-4 py-1.5 text-sm font-medium rounded-md transition-all ${filterMode === "my"
                                    ? "bg-white text-blue-600 shadow-sm"
                                    : "text-gray-500 hover:text-gray-700"
                                    }`}
                            >
                                My Contributions
                            </button>
                        </div>
                    </div>
                </div>

                {/* Table Content */}
                <div className="flex-1 overflow-auto px-8 py-6">
                    <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
                        <table className="w-full text-left border-collapse">
                            <thead>
                                <tr className="bg-gray-50 border-b border-gray-200">
                                    <th className="px-6 py-4 text-xs font-semibold text-gray-500 uppercase tracking-wider w-1/3">Question</th>
                                    <th className="px-6 py-4 text-xs font-semibold text-gray-500 uppercase tracking-wider w-1/3">Answer</th>
                                    <th className="px-6 py-4 text-xs font-semibold text-gray-500 uppercase tracking-wider">Contributor</th>
                                    <th className="px-6 py-4 text-xs font-semibold text-gray-500 uppercase tracking-wider text-right">Actions</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-gray-100">
                                {isLoading ? (
                                    Array.from({ length: 5 }).map((_, i) => (
                                        <tr key={i} className="animate-pulse">
                                            <td colSpan={4} className="px-6 py-8">
                                                <div className="h-4 bg-gray-100 rounded w-full mb-2"></div>
                                                <div className="h-3 bg-gray-50 rounded w-2/3"></div>
                                            </td>
                                        </tr>
                                    ))
                                ) : contributions.length === 0 ? (
                                    <tr>
                                        <td colSpan={4} className="px-6 py-12 text-center text-gray-500">                                            <div className="flex flex-col items-center gap-2">
                                                <div className="p-3 bg-gray-50 rounded-full">
                                                    <Filter className="w-6 h-6 text-gray-400" />
                                                </div>
                                                <p>No contributions found matching your criteria.</p>
                                            </div>
                                        </td>
                                    </tr>
                                ) : (
 contributions.map((item) => (
  <tr key={item.id} className="group hover:bg-blue-50/30 transition-colors border-b md:border-none">
    {/* Question - Primary Info */}
    <td className="px-4 py-4 md:px-6 block md:table-cell">
      <div className="flex flex-col">
        <span className="md:hidden text-[10px] font-bold uppercase text-gray-400 mb-1">Question</span>
        <div className="text-sm font-semibold text-gray-900 leading-tight">
          {(() => {
            const words = item.question.split(/\s+/);
            return words.length <= 6 ? item.question : words.slice(0, 6).join(" ") + "...";
          })()}
        </div>
      </div>
    </td>

    {/* Answer - Secondary Info */}
    <td className="px-4 py-2 md:px-6 md:py-4 block md:table-cell">
      <div className="flex flex-col">
        <span className="md:hidden text-[10px] font-bold uppercase text-gray-400 mb-1">Answer</span>
        <div className="text-sm text-gray-600 leading-relaxed">
          {(() => {
            const words = item.answer.split(/\s+/);
            return words.length <= 6 ? item.answer : words.slice(0, 6).join(" ") + "...";
          })()}
        </div>
      </div>
    </td>

    {/* Contributor & Date - Grouped for Mobile */}
    <td className="px-4 py-2 md:px-6 md:py-4 block md:table-cell">
      <div className="flex items-center justify-between md:flex-col md:items-start gap-1">
        <div className="flex flex-col">
           <span className="md:hidden text-[10px] font-bold uppercase text-gray-400">Contributor</span>
           <span className="text-sm text-gray-700">{item.createdByName || 'Anonymous'}</span>
        </div>
        <div className="flex flex-col text-right md:text-left">
           <span className="md:hidden text-[10px] font-bold uppercase text-gray-400">Date</span>
           <span className="text-xs text-gray-400">
             {(() => {
               if (!item.createdAt) return 'N/A';
               const date = new Date(item.createdAt);
               return isNaN(date.getTime()) ? 'N/A' : format(date, "MMM d, yyyy");
             })()}
           </span>        </div>
      </div>
    </td>

    {/* Actions - Fixed Bottom or Right */}
    <td className="px-4 py-4 md:px-6 md:py-4 block md:table-cell text-right">
      <div className="flex justify-end gap-1 md:gap-2">
        <Button
          variant="ghost"
          size="icon"
          onClick={() => handleView(item)}
          className="h-9 w-9 text-blue-600 bg-blue-50 md:bg-transparent md:text-gray-400 md:hover:text-blue-600"
        >
          <Eye className="w-4 h-4" />
        </Button>
        
        {userId === item.createdBy && (
          <>
            <Button
              variant="ghost"
              size="icon"
              onClick={() => handleEdit(item)}
              className="h-9 w-9 text-amber-600 bg-amber-50 md:bg-transparent md:text-gray-400 md:hover:text-blue-600"
            >
              <Edit2 className="w-4 h-4" />
            </Button>
            <Button
              variant="ghost"
              size="icon"
              onClick={() => handleDelete(item.id)}
              className="h-9 w-9 text-red-600 bg-red-50 md:bg-transparent md:text-gray-400 md:hover:text-red-600"
            >
              <Trash2 className="w-4 h-4" />
            </Button>
          </>
        )}
      </div>
    </td>
  </tr>
))
                                )}
                            </tbody>
                        </table>
                    </div>

                    {/* Pagination */}
                    {totalPages > 1 && (
                        <div className="mt-6 flex items-center justify-between">
                            <p className="text-sm text-gray-500">
                                Showing <span className="font-medium">{(page - 1) * pageSize + 1}</span> to{" "}
                                <span className="font-medium">{Math.min(page * pageSize, total)}</span> of{" "}
                                <span className="font-medium">{total}</span> results
                            </p>
                            <div className="flex items-center justify-end flex-1">
                                <div className="flex gap-2">
                                    <Button
                                        variant="outline"
                                        size="sm"
                                        onClick={() => updateParams({ page: Math.max(1, page - 1) })}
                                        disabled={page === 1}
                                        className="flex items-center gap-1"
                                    >
                                        <ChevronLeft className="w-4 h-4" />
                                        Previous
                                    </Button>
                                    <div className="flex justify-center items-center gap-1">
                                        {Array.from({ length: Math.min(totalPages, 5) }).map((_, i) => {
                                            const pageNum = Math.max(1, Math.min(totalPages - 4, page - 2)) + i;
                                            return (
                                                <button
                                                    key={pageNum}
                                                    onClick={() => updateParams({ page: pageNum })}
                                                    className={`flex items-center justify-center w-8 h-8 rounded-md text-sm font-medium transition-colors ${page === pageNum
                                                        ? "bg-blue-600 text-white shadow-sm"
                                                        : "text-gray-600 hover:bg-gray-100"
                                                        }`}
                                                >
                                                   <span className="leading-none">{pageNum}</span>
                                                </button>
                                            );
                                        })}
                                    </div>
                                    <Button
                                        variant="outline"
                                        size="sm"
                                        onClick={() => updateParams({ page: Math.min(totalPages, page + 1) })}
                                        disabled={page === totalPages}
                                        className="flex items-center gap-1"
                                    >
                                        Next
                                        <ChevronRight className="w-4 h-4" />
                                    </Button>
                                </div>
                            </div>
                        </div>
                    )}
                </div>
            </div>

            {isModalOpen && (
                <ContributionModal
                    isOpen={isModalOpen}
                    onClose={() => {
                        setIsModalOpen(false);
                        setEditingContribution(null);
                    }}
                    onSubmit={handleSubmit}
                    initialQuestion={editingContribution?.question}
                    initialAnswer={editingContribution?.answer}
                    initialAssumption={editingContribution?.assumption || ''}
                    initialTargetMaterial={editingContribution?.targetMaterial || ''}
                    isReadOnly={isViewOnly}
                />
            )}

            {deleteModalOpen && (
                <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
                    <div className="bg-white rounded-lg shadow-xl max-w-sm w-full">
                        <div className="p-6">
                            <h3 className="text-lg font-semibold text-gray-900 mb-2">
                                Delete Contribution
                            </h3>
                            <p className="text-gray-600 mb-6">
                                Are you sure you want to delete this contribution?
                            </p>
                            <div className="flex justify-end gap-3">
                                <Button
                                    variant="outline"
                                    onClick={cancelDelete}
                                >
                                    Cancel
                                </Button>
                                <Button
                                    variant="destructive"
                                    onClick={confirmDelete}
                                >
                                    Delete
                                </Button>
                            </div>
                        </div>
                    </div>
                </div>
            )}
        </BasicLayout>
    );
};
