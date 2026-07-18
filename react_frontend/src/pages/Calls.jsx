import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import DashboardLayout from '../components/DashboardLayout';
import Footer from '../components/Footer';
import { api } from '../services/api';

const Calls = () => {
    const navigate = useNavigate();
    const [calls, setCalls] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [statusFilter, setStatusFilter] = useState('all');
    const [searchTerm, setSearchTerm] = useState('');
    const [pagination, setPagination] = useState({
        total: 0,
        page: 1,
        pages: 1,
        limit: 12
    });

    const fetchCalls = useCallback(async (page = 1) => {
        try {
            setLoading(true);
            const params = {
                page,
                limit: pagination.limit,
                search: searchTerm || undefined
            };

            const data = await api.getCalls(params);
            setCalls(data.items || []);
            setPagination({
                total: data.total,
                page: data.page,
                pages: data.pages,
                limit: data.limit
            });
            setError(null);
        } catch (err) {
            console.error("Failed to fetch calls:", err);
            setError("Unable to retrieve call logs. Please try again later.");
        } finally {
            setLoading(false);
        }
    }, [searchTerm, pagination.limit]);

    useEffect(() => {
        fetchCalls();
    }, [fetchCalls]);
    // console.log(data);
    // console.log("hello mate", calls);
    const filteredCalls = statusFilter === 'all'
        ? calls
        : statusFilter === 'missed'
            ? calls.filter(c => ['missed', 'initiated'].includes(c.call_status || c.status))
            : calls.filter(c => (c.call_status || c.status) === statusFilter);

    const getStatusStyles = (status) => {
        const s = status?.toLowerCase();
        if (s === 'done' || s === 'completed') {
            return {
                bg: 'bg-emerald-50 text-emerald-600 border-emerald-100',
                icon: 'fa-check-circle',
                label: 'Processed'
            };
        }
        if (s === 'pending' || s === 'in_progress') {
            return {
                bg: 'bg-amber-50 text-amber-600 border-amber-100',
                icon: 'fa-clock',
                label: 'Active'
            };
        }
        if (s === 'failed' || s === 'error') {
            return {
                bg: 'bg-rose-50 text-rose-600 border-rose-100',
                icon: 'fa-exclamation-triangle',
                label: 'Failed'
            };
        }
        if (s === 'missed' || s === 'initiated') {
            return {
                bg: 'bg-rose-50 text-rose-600 border-rose-100',
                icon: 'fa-phone-slash',
                label: 'Missed'
            };
        }
        return {
            bg: 'bg-slate-50 text-slate-600 border-slate-100',
            icon: 'fa-question-circle',
            label: status || 'Unknown'
        };
    };

    const formatDuration = (secs) => {
        const s = parseInt(secs || 0);
        if (s < 60) return `${s}s`;
        const mins = Math.floor(s / 60);
        const remainingSecs = s % 60;
        return `${mins}m ${remainingSecs}s`;
    };

    return (
        <DashboardLayout>
            <div className="min-h-screen bg-slate-50/50">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
                    {/* Header Section */}
                    <div className="flex flex-col md:flex-row md:items-center justify-between mb-8 gap-4">
                        <div>
                            <div className="flex items-center gap-2.5 mb-1">
                                <div className="w-8 h-8 bg-primary-600 rounded-lg flex items-center justify-center text-white shadow-sm">
                                    <i className="fas fa-headset text-sm"></i>
                                </div>
                                <h1 className="text-2xl font-extrabold text-gray-900 tracking-tight font-display">Intelligence Logs</h1>
                            </div>
                            <p className="text-[10px] font-black text-gray-400 uppercase tracking-widest pl-0.5">
                                {pagination.total} Transmission Records
                            </p>
                        </div>

                        <div className="flex flex-wrap items-center gap-4">
                            <div className="relative group">
                                <i className="fas fa-search absolute left-3.5 top-1/2 -translate-y-1/2 text-gray-400 group-focus-within:text-primary-500 transition-colors text-xs"></i>
                                <input
                                    type="text"
                                    placeholder="Search Transcripts..."
                                    value={searchTerm}
                                    onChange={(e) => setSearchTerm(e.target.value)}
                                    className="pl-9 pr-4 py-2 bg-white/80 border border-gray-200 rounded-xl text-xs font-semibold focus:ring-2 focus:ring-primary-500/10 focus:border-primary-400 outline-none w-full md:w-56 shadow-sm hover:border-gray-300 transition-all"
                                />
                            </div>

                            <div className="relative">
                                <i className="fas fa-filter absolute left-3.5 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none text-xs"></i>
                                <select
                                    value={statusFilter}
                                    onChange={(e) => setStatusFilter(e.target.value)}
                                    className="pl-9 pr-8 py-2 bg-white/80 border border-gray-200 rounded-xl text-xs font-semibold appearance-none focus:ring-2 focus:ring-primary-500/10 focus:border-primary-400 outline-none shadow-sm hover:border-gray-300 transition-all cursor-pointer"
                                >
                                    <option value="all">All Portals</option>
                                    <option value="done">Done</option>
                                    <option value="pending">Pending</option>
                                    <option value="missed">Missed</option>
                                    <option value="failed">Failed</option>
                                </select>
                                <i className="fas fa-chevron-down absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 text-[9px] pointer-events-none"></i>
                            </div>
                        </div>
                    </div>

                    {error && (
                        <div className="bg-rose-50 border border-rose-100 text-rose-600 px-6 py-4 rounded-2xl flex items-center gap-4 mb-8">
                            <i className="fas fa-exclamation-circle text-xl"></i>
                            <p className="font-bold">{error}</p>
                        </div>
                    )}

                    {/* Grid */}
                    {loading ? (
                        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                            {[1, 2, 3, 4, 5, 6].map(i => (
                                <div key={i} className="bg-white/40 backdrop-blur-md border border-gray-200/50 rounded-2xl p-6 h-56 animate-pulse"></div>
                            ))}
                        </div>
                    ) : filteredCalls.length > 0 ? (
                        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                            {filteredCalls.map((call, idx) => {
                                const styles = getStatusStyles(call.call_status || call.status);
                                return (
                                    <div
                                        key={call._id}
                                        style={{ animationDelay: `${idx * 0.05}s` }}
                                        onClick={() => navigate(`/calls/${call._id}`)}
                                        className="group relative bg-white/70 backdrop-blur-md border border-gray-200/50 rounded-2xl p-5 shadow-sm hover:shadow-md transition-all duration-300 cursor-pointer animate-fade-in-up hover:-translate-y-1 overflow-hidden"
                                    >
                                        <div className="absolute top-0 right-0 w-24 h-24 bg-gradient-to-br from-primary-50/30 to-transparent rounded-bl-full -mr-8 -mt-8 group-hover:scale-125 transition-transform duration-500"></div>

                                        <div className="relative z-10">
                                            <div className="flex justify-between items-start mb-4">
                                                <div className={`px-2.5 py-0.5 rounded border ${styles.bg} text-[9px] font-bold uppercase tracking-wider flex items-center gap-1.5`}>
                                                    <i className={`fas ${styles.icon} text-[8px]`}></i>
                                                    {styles.label}
                                                </div>
                                                <div className="text-[9px] font-bold text-gray-400 bg-gray-50/80 px-2 py-0.5 rounded border border-gray-100">
                                                    ID: {call._id.slice(-6).toUpperCase()}
                                                </div>
                                            </div>

                                            <h3 className="text-base font-extrabold text-gray-800 mb-3 line-clamp-1 group-hover:text-primary-600 transition-colors leading-tight font-display">
                                                {call.call_summary_title || call.title || (call.status === 'missed' || call.call_status === 'initiated' ? "Missed Call" : "Transmission")}
                                            </h3>

                                            <div className="flex items-center gap-4 mb-4">
                                                <div className="flex items-center gap-1.5">
                                                    <div className="w-7 h-7 bg-gray-50 border border-gray-100 rounded-md flex items-center justify-center text-gray-400">
                                                        <i className="fas fa-hourglass-half text-[10px]"></i>
                                                    </div>
                                                    <div>
                                                        <p className="text-[8px] font-bold text-gray-400 uppercase tracking-tighter">Dur</p>
                                                        <p className="text-[11px] font-bold text-gray-700">{formatDuration(call.call_duration_secs || call.duration)}</p>
                                                    </div>
                                                </div>
                                                <div className="flex items-center gap-1.5">
                                                    <div className="w-7 h-7 bg-gray-50 border border-gray-100 rounded-md flex items-center justify-center text-gray-400">
                                                        <i className="fas fa-calendar-alt text-[10px]"></i>
                                                    </div>
                                                    <div>
                                                        <p className="text-[8px] font-bold text-gray-400 uppercase tracking-tighter">Date</p>
                                                        <p className="text-[11px] font-bold text-gray-700">
                                                            {call.created_at ? new Date(call.created_at).toLocaleDateString([], { month: 'short', day: 'numeric' }) : 'Historic'}
                                                        </p>
                                                    </div>
                                                </div>
                                            </div>

                                            <div className="bg-gray-50/30 rounded-xl p-3 border border-gray-100/50 group-hover:bg-white transition-colors duration-300">
                                                <p className="text-[11px] text-gray-500 font-medium leading-relaxed line-clamp-2 italic">
                                                    "{call.transcript_summary || call.summary || "No intelligence summary available for this transmission."}"
                                                </p>
                                            </div>
                                        </div>
                                    </div>
                                );
                            })}
                        </div>
                    ) : (
                        <div className="flex flex-col items-center justify-center py-20 px-4 bg-gray-50/50 rounded-[3rem] border-2 border-dashed border-gray-200 animate-fade-in">
                            <div className="w-20 h-20 bg-white rounded-3xl flex items-center justify-center text-gray-300 shadow-soft mb-6">
                                <i className="fas fa-phone-slash text-3xl"></i>
                            </div>
                            <h3 className="text-2xl font-black text-dark-900 mb-2">Silence Detected</h3>
                            <p className="text-gray-500 font-bold text-center max-w-sm">
                                No matching transmissions found in the intelligence logs. Try adjusting your filters.
                            </p>
                        </div>
                    )}

                    {/* Pagination */}
                    {!loading && pagination.pages > 1 && (
                        <div className="mt-12 flex justify-center gap-2">
                            {Array.from({ length: pagination.pages }, (_, i) => i + 1).map(p => (
                                <button
                                    key={p}
                                    onClick={() => fetchCalls(p)}
                                    className={`w-12 h-12 rounded-2xl flex items-center justify-center font-black transition-all ${pagination.page === p
                                        ? 'bg-dark-900 text-white shadow-lg'
                                        : 'bg-white text-gray-400 hover:text-indigo-500 border border-gray-100 shadow-soft'
                                        }`}
                                >
                                    {p}
                                </button>
                            ))}
                        </div>
                    )}
                </div>
            </div>
            <Footer />
        </DashboardLayout>
    );
};

export default Calls;
