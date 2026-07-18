import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import DashboardLayout from '../components/DashboardLayout';
import Footer from '../components/Footer';
import { api } from '../services/api';

const CallDetail = () => {
    const { id } = useParams();
    const navigate = useNavigate();
    const [call, setCall] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    useEffect(() => {
        const fetchCall = async () => {
            try {
                setLoading(true);
                const data = await api.getCall(id);
                setCall(data);
                setError(null);
            } catch (err) {
                console.error("Failed to fetch call details:", err);
                setError("Transmission detail lost. The log may have been purged or relocated.");
            } finally {
                setLoading(false);
            }
        };
        fetchCall();
    }, [id]);

    if (loading) {
        return (
            <DashboardLayout>
                <div className="max-w-5xl mx-auto px-4 py-12 animate-pulse">
                    <div className="h-8 bg-gray-200 rounded-xl w-64 mb-8"></div>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-12">
                        <div className="h-32 bg-gray-100 rounded-[2rem]"></div>
                        <div className="h-32 bg-gray-100 rounded-[2rem]"></div>
                        <div className="h-32 bg-gray-100 rounded-[2rem]"></div>
                    </div>
                    <div className="h-96 bg-gray-100 rounded-[2.5rem]"></div>
                </div>
            </DashboardLayout>
        );
    }

    if (error || !call) {
        return (
            <DashboardLayout>
                <div className="max-w-5xl mx-auto px-4 py-20 text-center">
                    <div className="w-20 h-20 bg-rose-50 text-rose-500 rounded-3xl flex items-center justify-center mx-auto mb-6 shadow-soft">
                        <i className="fas fa-exclamation-triangle text-3xl"></i>
                    </div>
                    <h2 className="text-3xl font-black text-dark-900 mb-4 tracking-tight">Transmission Error</h2>
                    <p className="text-gray-500 font-bold mb-8">{error || "The requested transmission record is unavailable."}</p>
                    <button
                        onClick={() => navigate('/calls')}
                        className="px-8 py-4 bg-dark-900 text-white rounded-2xl font-black shadow-hard hover:-translate-y-1 transition-all"
                    >
                        Return to Logs
                    </button>
                </div>
            </DashboardLayout>
        );
    }

    return (
        <DashboardLayout>
            <div className="min-h-screen bg-slate-50/50">
                <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
                    {/* Navigation Header */}
                    <div className="flex items-center justify-between mb-10">
                        <button
                            onClick={() => navigate('/calls')}
                            className="flex items-center gap-2.5 text-[10px] font-black text-gray-400 hover:text-primary-600 transition-colors group"
                        >
                            <div className="w-8 h-8 rounded-lg border border-gray-200 bg-white flex items-center justify-center shadow-sm group-hover:shadow-primary-100 transition-all">
                                <i className="fas fa-arrow-left text-[10px]"></i>
                            </div>
                            <span className="uppercase tracking-widest">Back to Logs</span>
                        </button>

                        <div className="flex items-center gap-3">
                            <div className={`px-3 py-1 rounded-md border text-[9px] font-bold uppercase tracking-wider shadow-sm ${call.call_status === 'done' || call.status === 'completed' ? 'bg-emerald-50 text-emerald-600 border-emerald-100' :
                                call.call_status === 'pending' || call.status === 'in_progress' ? 'bg-amber-50 text-amber-600 border-amber-100' :
                                    (call.status === 'missed' || call.call_status === 'initiated') ? 'bg-rose-50 text-rose-600 border-rose-100' :
                                        'bg-slate-50 text-slate-600 border-slate-100'
                                }`}>
                                {call.status === 'missed' || call.call_status === 'initiated' ? 'Missed' : (call.call_status || 'Processed')}
                            </div>
                            <div className="text-[9px] font-bold text-gray-400 uppercase tracking-wider bg-white border border-gray-200 px-3 py-1 rounded-md shadow-sm">
                                Ref: {call._id.slice(-6).toUpperCase()}
                            </div>
                        </div>
                    </div>

                    {/* Main Title Card */}
                    <div className="bg-white/80 backdrop-blur-md border border-gray-200/50 rounded-2xl p-6 shadow-sm mb-6 relative overflow-hidden">
                        <div className="absolute top-0 right-0 w-48 h-48 bg-gradient-to-br from-primary-50/20 to-transparent rounded-full -mr-24 -mt-24"></div>
                        <h1 className="text-2xl font-extrabold text-gray-900 tracking-tight mb-5 relative z-10 font-display">
                            {call.call_summary_title || (call.status === 'missed' || call.call_status === 'initiated' ? "Missed Call" : "Intelligence Transmission")}
                        </h1>

                        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 relative z-10">
                            <div className="bg-blue-50/30 border border-blue-100/50 p-4 rounded-xl flex items-center gap-4">
                                <div className="w-10 h-10 bg-white rounded-lg shadow-sm flex items-center justify-center text-blue-500 border border-blue-50">
                                    <i className="fas fa-calendar-alt text-sm"></i>
                                </div>
                                <div>
                                    <p className="text-[8px] font-bold text-gray-400 uppercase tracking-tighter mb-0.5">Observation Date</p>
                                    <p className="text-sm font-bold text-gray-700">{call.meeting_date || "N/A"}</p>
                                </div>
                            </div>
                            <div className="bg-emerald-50/30 border border-emerald-100/50 p-4 rounded-xl flex items-center gap-4">
                                <div className="w-10 h-10 bg-white rounded-lg shadow-sm flex items-center justify-center text-emerald-500 border border-emerald-50">
                                    <i className="fas fa-clock text-sm"></i>
                                </div>
                                <div>
                                    <p className="text-[8px] font-bold text-gray-400 uppercase tracking-tighter mb-0.5">Time Captured</p>
                                    <p className="text-sm font-bold text-gray-700">{call.meeting_time || "N/A"}</p>
                                </div>
                            </div>
                            <div className="bg-amber-50/30 border border-amber-100/50 p-4 rounded-xl flex items-center gap-4">
                                <div className="w-10 h-10 bg-white rounded-lg shadow-sm flex items-center justify-center text-amber-500 border border-amber-50">
                                    <i className="fas fa-map-marker-alt text-sm"></i>
                                </div>
                                <div>
                                    <p className="text-[8px] font-bold text-gray-400 uppercase tracking-tighter mb-0.5">Zone / Sector</p>
                                    <p className="text-sm font-bold text-gray-700">{call.meeting_location || "Remote"}</p>
                                </div>
                            </div>
                        </div>
                    </div>

                    {/* Intelligence Summary Section */}
                    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
                        <div className="lg:col-span-2">
                            <div className="bg-gray-900 rounded-2xl p-6 text-white shadow-md relative overflow-hidden group h-full flex flex-col justify-center">
                                <i className="fas fa-comment-alt absolute bottom-0 right-0 text-7xl text-white/5 -mb-4 -mr-4 group-hover:scale-110 transition-transform duration-1000"></i>
                                <h3 className="text-[9px] font-bold text-gray-500 uppercase tracking-[0.2em] mb-3 flex items-center gap-2">
                                    <span className="w-6 h-[1px] bg-gray-700"></span> Summary Intelligence
                                </h3>
                                <p className="text-lg font-semibold leading-relaxed text-gray-300 selection:bg-primary-500/30">
                                    {call.transcript_summary || (call.status === 'missed' || call.call_status === 'initiated' ? "The recipient did not answer the transmission." : "Automated analysis pending.")}
                                </p>
                            </div>
                        </div>

                        {/* Audio recording placeholder */}
                        <div className="bg-white/80 backdrop-blur-md border border-gray-200/50 rounded-2xl p-6 shadow-sm flex flex-col justify-center items-center text-center">
                            <div className="w-14 h-14 bg-gray-50 text-gray-400 rounded-xl flex items-center justify-center shadow-inner mb-4 border border-gray-100">
                                <i className="fas fa-microphone-alt text-lg"></i>
                            </div>
                            <h4 className="text-base font-extrabold text-gray-800 mb-1 tracking-tight font-display">Vocal Analysis</h4>
                            <p className="text-[9px] font-bold text-gray-400 uppercase tracking-widest mb-4 px-2">Recorded session protocol enabled</p>

                            {call.audio ? (
                                <div className="w-full px-2">
                                    <audio controls className="w-full h-8 accent-primary-600 scale-90">
                                        <source src={`http://localhost:5000/static/${call.audio}`} type="audio/mpeg" />
                                    </audio>
                                </div>
                            ) : (
                                <div className="px-4 py-2 bg-gray-50/50 rounded-lg border border-gray-100/50 text-[8px] font-bold text-gray-400 uppercase tracking-widest">
                                    No audio available
                                </div>
                            )}
                        </div>
                    </div>

                    {/* Full Transcript Section */}
                    <div className="bg-white/80 backdrop-blur-md border border-gray-200/50 rounded-2xl overflow-hidden shadow-sm">
                        <div className="px-6 py-4 border-b border-gray-100 bg-white/50 flex items-center justify-between">
                            <h3 className="text-base font-extrabold text-gray-800 tracking-tight flex items-center gap-2.5 font-display">
                                <i className="fas fa-stream text-primary-500 text-sm"></i> Full Transaction Log
                            </h3>
                            <div className="flex gap-1.5 grayscale opacity-30">
                                <div className="w-2 h-2 rounded-full bg-gray-400"></div>
                                <div className="w-2 h-2 rounded-full bg-gray-300"></div>
                                <div className="w-2 h-2 rounded-full bg-gray-200"></div>
                            </div>
                        </div>

                        <div className="p-6 space-y-5 max-h-[500px] overflow-y-auto scrollbar-hide bg-gray-50/20">
                            {Array.isArray(call.transcript) && call.transcript.length > 0 ? (
                                call.transcript.map((line, idx) => (
                                    <div key={idx} className={`flex ${line.role === 'agent' ? 'justify-start' : 'justify-end'} animate-fade-in-up`} style={{ animationDelay: `${idx * 0.1}s` }}>
                                        <div className={`max-w-[75%] relative group`}>
                                            <div className={`text-[8px] font-bold uppercase tracking-widest mb-1 px-1 ${line.role === 'agent' ? 'text-primary-400' : 'text-emerald-400 text-right'}`}>
                                                {line.role}
                                            </div>
                                            <div className={`px-4 py-3 rounded-xl text-xs font-medium leading-relaxed shadow-sm transition-all duration-300 ${line.role === 'agent'
                                                ? 'bg-white text-gray-700 border border-gray-100 rounded-tl-none'
                                                : 'bg-primary-600 text-white rounded-tr-none shadow-primary-100'
                                                }`}>
                                                {line.message}
                                            </div>
                                        </div>
                                    </div>
                                ))
                            ) : typeof call.transcript === 'string' ? (
                                <div className="py-20 text-center">
                                    <div className="w-16 h-16 bg-rose-50 text-rose-500 rounded-full flex items-center justify-center mx-auto mb-4 border border-rose-100">
                                        <i className="fas fa-phone-slash text-xl"></i>
                                    </div>
                                    <p className="text-sm font-bold text-dark-900 uppercase tracking-widest">{call.transcript}</p>
                                </div>
                            ) : (
                                <div className="py-20 text-center">
                                    <div className="w-16 h-16 bg-gray-50 text-gray-200 rounded-full flex items-center justify-center mx-auto mb-4 border-2 border-dashed border-gray-100">
                                        <i className="fas fa-quote-left text-xl"></i>
                                    </div>
                                    <p className="text-sm font-bold text-gray-400 uppercase tracking-widest italic">Transcript body is encrypted or missing.</p>
                                </div>
                            )}
                        </div>
                    </div>
                </div>
            </div>
            <Footer />
        </DashboardLayout>
    );
};

export default CallDetail;
