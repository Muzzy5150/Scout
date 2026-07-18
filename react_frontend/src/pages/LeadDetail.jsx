import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import DashboardLayout from '../components/DashboardLayout';
import { api } from '../services/api';
import Footer from '../components/Footer';

const LeadDetail = () => {
    const { id } = useParams();
    const navigate = useNavigate();
    const [lead, setLead] = useState(null);
    const [loading, setLoading] = useState(true);
    const [activeTab, setActiveTab] = useState('history');
    const [showModal, setShowModal] = useState(false);
    const [modalType, setModalType] = useState('');
    const [currentStatus, setCurrentStatus] = useState('Active Contact');
    const [callDeploying, setCallDeploying] = useState(false);
    const [callStatus, setCallStatus] = useState(null); // 'success' | 'error' | 'already_pending' | null
    const [callMessage, setCallMessage] = useState('');

    useEffect(() => {
        const fetchLead = async () => {
            try {
                setLoading(true);
                const data = await api.getListing(id);
                setLead(data);
            } catch (err) {
                console.error("Failed to fetch lead", err);
            } finally {
                setLoading(false);
            }
        };
        if (id) fetchLead();
    }, [id]);

    const handleActionClick = (type) => {
        setModalType(type);
        setShowModal(true);
    };

    const handleDeployCall = async () => {
        if (callDeploying) return;
        setCallDeploying(true);
        setCallStatus(null);
        setCallMessage('');
        try {
            const result = await api.deployCall(id);
            setCallStatus(result.status === 'already_pending' ? 'already_pending' : 'success');
            setCallMessage(result.message);
        } catch (err) {
            setCallStatus('error');
            setCallMessage(err.message || 'Failed to deploy call');
        } finally {
            setCallDeploying(false);
        }
    };

    if (loading) {
        return (
            <div className="flex h-screen items-center justify-center bg-gray-50">
                <p className="text-xl font-bold gradient-text animate-pulse">Synthesizing Lead Intelligence...</p>
            </div>
        );
    }

    if (!lead) {
        return (
            <DashboardLayout>
                <div className="flex flex-col items-center justify-center h-[60vh]">
                    <i className="fas fa-exclamation-triangle text-4xl text-yellow-500 mb-4"></i>
                    <h2 className="text-2xl font-bold text-dark-900">Lead Not Found</h2>
                    <p className="text-gray-500 mt-2">The requested intelligence profile does not exist.</p>
                    <button onClick={() => navigate('/dashboard')} className="mt-6 px-6 py-2 bg-primary-600 text-white rounded-xl font-bold shadow-lg">
                        Return to Dashboard
                    </button>
                </div>
            </DashboardLayout>
        );
    }

    return (
        <DashboardLayout>
            {/* Breadcrumb and Action Buttons */}
            <div className="flex flex-wrap justify-between items-center mb-8 gap-4 fade-in">
                <div className="flex items-center text-sm font-medium space-x-2">
                    <Link to="/dashboard" className="text-gray-400 hover:text-primary-600 transition-colors">Dashboard</Link>
                    <i className="fas fa-chevron-right text-gray-300 text-[10px]"></i>
                    <Link to="/leads" className="text-gray-400 hover:text-primary-600 transition-colors">Leads</Link>
                    <i className="fas fa-chevron-right text-gray-300 text-[10px]"></i>
                    <span className="text-dark-900 font-bold tracking-tight">{lead.title}</span>
                </div>
                <div className="flex items-center space-x-4">
                    <button
                        onClick={handleDeployCall}
                        disabled={callDeploying}
                        className="hover-lift px-6 py-2.5 bg-primary-600 text-white rounded-2xl text-sm font-bold hover:bg-primary-700 transition-all shadow-hard flex items-center disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                        <i className={`fas ${callDeploying ? 'fa-spinner fa-spin' : 'fa-phone'} mr-2`}></i> {callDeploying ? 'Deploying...' : 'Reach Agent'}
                    </button>
                    <button
                        onClick={() => handleActionClick('Email')}
                        className="hover-lift px-6 py-2.5 bg-dark-900 text-white rounded-2xl text-sm font-bold hover:bg-dark-800 transition-all shadow-hard flex items-center"
                    >
                        <i className="fas fa-envelope mr-2"></i> Quick Notify
                    </button>
                </div>
            </div>

            {/* Lead Status Bar */}
            <div className="bg-white/70 backdrop-blur-xl border border-white/40 shadow-soft rounded-3xl p-6 mb-8 flex flex-wrap justify-between items-center gap-4 fade-in">
                <div className="flex items-center space-x-4">
                    <div className="flex items-center bg-green-50 px-4 py-2 rounded-2xl border border-green-100 shadow-sm">
                        <span className="bg-green-500 w-2.5 h-2.5 rounded-full mr-3 animate-pulse"></span>
                        <span className="text-xs font-black text-green-600 uppercase tracking-widest">{currentStatus || 'Active Lead'}</span>
                    </div>
                    <div className="h-6 w-px bg-gray-200"></div>
                    {/* <div className="flex -space-x-2">
                        <div className="w-8 h-8 rounded-full border-2 border-white bg-blue-500 flex items-center justify-center text-[10px] text-white font-bold">A1</div>
                        <div className="w-8 h-8 rounded-full border-2 border-white bg-indigo-500 flex items-center justify-center text-[10px] text-white font-bold">M2</div>
                    </div> */}
                </div>
                <div className="flex items-center text-sm font-bold text-gray-400">
                    <i className="far fa-clock mr-2"></i> Incoming: <span className="text-dark-900 ml-2">{lead.incoming_time || lead.post_time}</span>
                </div>
            </div>

            {/* Call Deployment Status Banner */}
            {callStatus && (
                <div className={`rounded-2xl p-4 mb-8 flex items-center justify-between fade-in ${
                    callStatus === 'success' ? 'bg-green-50 border border-green-200' :
                    callStatus === 'already_pending' ? 'bg-yellow-50 border border-yellow-200' :
                    'bg-red-50 border border-red-200'
                }`}>
                    <div className="flex items-center">
                        <i className={`fas ${
                            callStatus === 'success' ? 'fa-check-circle text-green-500' :
                            callStatus === 'already_pending' ? 'fa-clock text-yellow-500' :
                            'fa-exclamation-circle text-red-500'
                        } mr-3 text-lg`}></i>
                        <span className={`text-sm font-bold ${
                            callStatus === 'success' ? 'text-green-700' :
                            callStatus === 'already_pending' ? 'text-yellow-700' :
                            'text-red-700'
                        }`}>{callMessage}</span>
                    </div>
                    <button onClick={() => setCallStatus(null)} className="text-gray-400 hover:text-gray-600 transition-colors">
                        <i className="fas fa-times"></i>
                    </button>
                </div>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                {/* Left Column - Car Details */}
                <div className="lg:col-span-2 space-y-6">
                    {/* Vehicle Showcase */}
                    <div className="bg-white/70 backdrop-blur-xl border border-white/40 shadow-soft rounded-3xl overflow-hidden fade-in">
                        <div className="p-6 border-b border-gray-100/50 flex justify-between items-center">
                            <h3 className="text-lg font-bold text-dark-900">Vehicle Showcase</h3>
                            <div className="flex space-x-2">
                                <div className="w-8 h-8 rounded-xl bg-gray-100 flex items-center justify-center text-gray-400 hover:bg-primary-50 hover:text-primary-600 transition-all cursor-pointer">
                                    <i className="fas fa-expand-alt text-xs"></i>
                                </div>
                            </div>
                        </div>
                        <div className="p-8 group relative">
                            <div className="aspect-video w-full rounded-[2rem] overflow-hidden shadow-2xl relative">
                                <img
                                    src={lead.image_url}
                                    alt={lead.title}
                                    className="w-full h-full object-cover transform group-hover:scale-105 transition-transform duration-1000"
                                />
                                <div className="absolute inset-0 bg-gradient-to-t from-black/20 to-transparent"></div>
                            </div>
                        </div>
                    </div>

                    {/* Vehicle Intelligence */}
                    <div className="bg-white/70 backdrop-blur-xl border border-white/40 shadow-soft rounded-3xl overflow-hidden fade-in">
                        <div className="p-6 border-b border-gray-100/50">
                            <h3 className="text-lg font-bold text-dark-900">Vehicle Intelligence</h3>
                        </div>
                        <div className="p-8 grid md:grid-cols-2 gap-8">
                            <div className="space-y-6">
                                <div>
                                    <p className="text-[10px] font-black text-gray-400 uppercase tracking-widest mb-1">Model Designation</p>
                                    <p className="text-xl font-bold text-dark-900">{lead.title}</p>
                                </div>
                                <div>
                                    <p className="text-[10px] font-black text-gray-400 uppercase tracking-widest mb-1">Valuation</p>
                                    <p className="text-2xl font-black text-primary-600">{lead.price}</p>
                                </div>
                            </div>
                            <div className="space-y-6">
                                <div>
                                    <p className="text-[10px] font-black text-gray-400 uppercase tracking-widest mb-1">Deployment Location</p>
                                    <p className="text-sm font-bold text-dark-900 flex items-center">
                                        <i className="fas fa-map-marker-alt mr-2 text-primary-500"></i>
                                        {lead.location || lead.State}
                                    </p>
                                </div>
                                <div>
                                    <p className="text-[10px] font-black text-gray-400 uppercase tracking-widest mb-1">Telemetry (Post Time)</p>
                                    <p className="text-sm font-bold text-dark-900">{lead.post_time}</p>
                                </div>
                            </div>
                            {(lead.odometer_miles || lead.Mileage || lead.mileage) && (
                                <div className="md:col-span-2 pt-6 border-t border-gray-100/50">
                                    <p className="text-[10px] font-black text-gray-400 uppercase tracking-widest mb-1">Odometer</p>
                                    <p className="text-sm font-bold text-dark-900">{lead.odometer_miles || lead.Mileage || lead.mileage} miles</p>
                                </div>
                            )}
                            <div className="md:col-span-2 pt-6 border-t border-gray-100/50">
                                <p className="text-[10px] font-black text-gray-400 uppercase tracking-widest mb-3">System Description</p>
                                <p className="text-sm text-gray-600 leading-relaxed font-medium bg-gray-50/50 p-4 rounded-2xl border border-gray-100">
                                    {lead.description || "No description available for this lucky find."}
                                </p>
                            </div>
                        </div>
                    </div>

                    {/* Operational Memory (Tabs) */}
                    <div className="bg-white/70 backdrop-blur-xl border border-white/40 shadow-soft rounded-3xl overflow-hidden fade-in">
                        <div className="p-2 border-b border-gray-100/50 bg-gray-50/50">
                            <div className="flex p-2 space-x-2">
                                <button
                                    onClick={() => setActiveTab('history')}
                                    className={`flex-1 py-3 px-6 text-sm font-black rounded-2xl transition-all duration-300 ${activeTab === 'history'
                                        ? 'bg-white text-primary-600 shadow-sm border border-primary-100'
                                        : 'text-gray-400 hover:text-gray-600 hover:bg-white/50'
                                        }`}
                                >
                                    <i className="fas fa-history mr-2"></i> Timeline
                                </button>
                                {/* <button
                                    onClick={() => setActiveTab('notes')}
                                    className={`flex-1 py-3 px-6 text-sm font-black rounded-2xl transition-all duration-300 ${activeTab === 'notes'
                                        ? 'bg-white text-primary-600 shadow-sm border border-primary-100'
                                        : 'text-gray-400 hover:text-gray-600 hover:bg-white/50'
                                        }`}
                                >
                                    <i className="fas fa-pen-nib mr-2"></i> Intel
                                </button> */}
                            </div>
                        </div>

                        {/* Contact History Content */}
                        <div className="p-8">
                            {activeTab === 'history' ? (
                                <div className="space-y-8 relative before:absolute before:inset-0 before:ml-5 before:-translate-x-px md:before:mx-auto md:before:translate-x-0 before:h-full before:w-0.5 before:bg-gradient-to-b before:from-transparent before:via-gray-200 before:to-transparent">
                                    {/* Combine Outreach and Calls into a sorted timeline */}
                                    {(() => {
                                        const timelineItems = [];

                                        // Add Outreach if lead was contacted
                                        if (lead.is_contacted || lead.contacted_at) {
                                            const outreachTime = lead.contacted_at
                                                ? new Date(lead.contacted_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                                                : "Earlier";

                                            timelineItems.push({
                                                type: 'outreach',
                                                title: 'Outreach Initiated',
                                                time: outreachTime,
                                                desc: 'Standard introduction template deployed.',
                                                status: 'Delivered',
                                                icon: 'fa-envelope',
                                                bg: 'bg-primary-600',
                                                date: lead.contacted_at || lead.created_at || new Date(0).toISOString()
                                            });
                                        }

                                        // Add Calls
                                        if (lead.calls && lead.calls.length > 0) {
                                            lead.calls.forEach(call => {
                                                const callTime = call.created_at
                                                    ? new Date(call.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                                                    : "Unknown";

                                                timelineItems.push({
                                                    type: 'call',
                                                    title: call.call_summary_title || (call.status === 'missed' ? 'Missed Call' : 'Voice Negotiation'),
                                                    time: callTime,
                                                    desc: call.transcript_summary || 'No summary available.',
                                                    duration: call.call_duration_secs ? `${Math.floor(call.call_duration_secs / 60)}:${(call.call_duration_secs % 60).toString().padStart(2, '0')} Duration` : null,
                                                    icon: (call.status === 'missed' || call.call_status === 'initiated') ? 'fa-phone-slash' : 'fa-phone-alt',
                                                    bg: (call.status === 'missed' || call.call_status === 'initiated') ? 'bg-rose-500' : 'bg-secondary-500',
                                                    date: call.created_at
                                                });
                                            });
                                        }

                                        // Sort by date (descending)
                                        timelineItems.sort((a, b) => new Date(b.date) - new Date(a.date));

                                        if (timelineItems.length === 0) {
                                            return (
                                                <div className="flex flex-col items-center justify-center py-20 px-4 text-center animate-fade-in relative overflow-hidden">
                                                    <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-48 h-48 bg-primary-50/50 rounded-full blur-3xl opacity-50"></div>
                                                    <div className="relative">
                                                        <div className="w-24 h-24 bg-gradient-to-br from-white to-gray-50 rounded-[2.5rem] shadow-hard flex items-center justify-center mb-8 border border-white mx-auto transform hover:scale-105 transition-transform duration-500 group-hover:rotate-3">
                                                            <div className="text-xl font-black gradient-text italic tracking-tighter opacity-40 px-2 text-center">To Be Initiated</div>
                                                        </div>
                                                        {/* <h4 className="text-xl font-black text-dark-900 mb-2 uppercase tracking-tight">System Silences</h4> */}
                                                        <p className="text-sm text-gray-400 font-bold uppercase tracking-widest mb-4">Awaiting Engagement Signal</p>
                                                        <p className="text-sm text-gray-500 font-medium max-w-[280px] mx-auto leading-relaxed">
                                                            No engagement protocols have been initiated. This timeline is ready for your first intelligence transmission.
                                                        </p>
                                                        <div className="mt-8 flex justify-center space-x-2">
                                                            <div className="w-1.5 h-1.5 rounded-full bg-primary-500 animate-pulse"></div>
                                                            <div className="w-1.5 h-1.5 rounded-full bg-primary-400 animate-pulse [animation-delay:200ms]"></div>
                                                            <div className="w-1.5 h-1.5 rounded-full bg-primary-300 animate-pulse [animation-delay:400ms]"></div>
                                                        </div>
                                                    </div>
                                                </div>
                                            );
                                        }

                                        return timelineItems.map((item, idx) => (
                                            <div key={idx} className="relative flex items-center justify-between md:justify-normal md:odd:flex-row-reverse group">
                                                <div className={`flex items-center justify-center w-10 h-10 rounded-full border border-white ${item.bg} text-white shadow shrink-0 md:order-1 md:group-odd:-translate-x-1/2 md:group-even:translate-x-1/2 z-10`}>
                                                    <i className={`fas ${item.icon} text-xs`}></i>
                                                </div>
                                                <div className="w-[calc(100%-4rem)] md:w-[calc(50%-2.5rem)] bg-white/70 backdrop-blur-xl border border-white/40 shadow-soft p-4 rounded-2xl hover-lift">
                                                    <div className="flex items-center justify-between space-x-2 mb-1">
                                                        <div className="font-bold text-dark-900 text-sm truncate pr-2">{item.title}</div>
                                                        <time className="font-bold text-[10px] text-indigo-500 uppercase tracking-tighter whitespace-nowrap">{item.time}</time>
                                                    </div>
                                                    <div className="text-xs text-gray-500 font-medium line-clamp-2">{item.desc}</div>
                                                    <div className="mt-2 flex items-center space-x-2">
                                                        {item.status && (
                                                            <>
                                                                <span className="w-2 h-2 rounded-full bg-green-500"></span>
                                                                <span className="text-[9px] font-black text-green-600 uppercase tracking-widest">{item.status}</span>
                                                            </>
                                                        )}
                                                        {item.duration && (
                                                            <span className="text-[9px] font-black text-gray-400 uppercase tracking-widest">{item.duration}</span>
                                                        )}
                                                    </div>
                                                </div>
                                            </div>
                                        ));
                                    })()}
                                </div>
                            ) : (
                                <form className="space-y-6" onSubmit={(e) => {
                                    e.preventDefault();
                                    alert('Intelligence captured successfully!');
                                }}>
                                    <div className="grid grid-cols-2 gap-4">
                                        <div>
                                            <label className="block text-[10px] font-black text-gray-400 uppercase tracking-widest mb-2 ml-1">Intel Type</label>
                                            <select className="w-full bg-gray-50/50 border border-gray-200 rounded-2xl p-3 text-sm font-bold focus:ring-2 focus:ring-primary-500 focus:outline-none transition-all">
                                                <option value="general">Strategy Note</option>
                                                <option value="call">Call Log</option>
                                                <option value="email">Email Intel</option>
                                                <option value="followup">Action Item</option>
                                            </select>
                                        </div>
                                        <div>
                                            <label className="block text-[10px] font-black text-gray-400 uppercase tracking-widest mb-2 ml-1">Priority</label>
                                            <select className="w-full bg-gray-50/50 border border-gray-200 rounded-2xl p-3 text-sm font-bold focus:ring-2 focus:ring-primary-500 focus:outline-none transition-all">
                                                <option>Normal</option>
                                                <option>High</option>
                                                <option>Critical</option>
                                            </select>
                                        </div>
                                    </div>
                                    <div>
                                        <label className="block text-[10px] font-black text-gray-400 uppercase tracking-widest mb-2 ml-1">Intelligence Data</label>
                                        <textarea rows="4" className="w-full bg-gray-50/50 border border-gray-200 rounded-[2rem] p-5 text-sm font-medium focus:ring-2 focus:ring-primary-500 focus:outline-none transition-all" placeholder="Synthesize observation here..."></textarea>
                                    </div>
                                    <div className="flex items-center justify-between">
                                        <label className="flex items-center cursor-pointer group">
                                            <input type="checkbox" className="hidden" />
                                            <div className="w-5 h-5 border-2 border-gray-200 rounded-lg mr-3 flex items-center justify-center transition-all">
                                                <i className="fas fa-check text-[10px] text-primary-600 opacity-0 group-hover:opacity-30"></i>
                                            </div>
                                            <span className="text-xs font-bold text-gray-500 group-hover:text-primary-600 transition-colors">Immediate Follow-up</span>
                                        </label>
                                        <button type="submit" className="hover-lift px-8 py-3 bg-primary-600 text-white rounded-2xl text-sm font-black shadow-hard">
                                            Commit Intel
                                        </button>
                                    </div>
                                </form>
                            )}
                        </div>
                    </div>
                </div>

                {/* Right Column - Seller & Actions */}
                <div className="space-y-6">
                    {/* Seller Profile Intelligence */}
                    <div className="bg-white/70 backdrop-blur-xl border border-white/40 shadow-soft rounded-3xl overflow-hidden fade-in">
                        <div className="p-6 border-b border-gray-100/50">
                            <h3 className="text-lg font-bold text-dark-900 flex items-center">
                                <i className="fas fa-id-badge mr-3 text-primary-500"></i>
                                Seller Profile
                            </h3>
                        </div>
                        <div className="p-8">
                            <div className="flex items-center mb-8 bg-gray-50/50 p-4 rounded-2xl border border-gray-100">
                                <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-gray-100 to-gray-200 flex items-center justify-center text-gray-500 shadow-sm">
                                    <i className="fas fa-user-tie text-xl"></i>
                                </div>
                                <div className="ml-4">
                                    <p className="text-sm font-black text-dark-900">{lead.title}</p>
                                    <p className="text-[10px] font-bold text-gray-400 uppercase tracking-widest">{lead.location || lead.State}</p>
                                </div>
                            </div>
                            <div className="space-y-6">
                                <div className="group cursor-pointer" onClick={() => handleActionClick('Call')}>
                                    <p className="text-[10px] font-black text-gray-400 uppercase tracking-widest mb-1 ml-1 group-hover:text-primary-600 transition-colors">Primary Channel</p>
                                    <div className="flex items-center justify-between p-3 rounded-2xl bg-white border border-gray-100 hover:border-primary-200 transition-all shadow-sm">
                                        <span className="text-sm font-bold text-dark-900">(Available via AI)</span>
                                        <div className="w-8 h-8 rounded-xl bg-green-50 text-green-600 flex items-center justify-center group-hover:bg-green-600 group-hover:text-white transition-all">
                                            <i className="fas fa-phone-alt text-xs"></i>
                                        </div>
                                    </div>
                                </div>
                                <div className="group cursor-pointer" onClick={() => handleActionClick('Email')}>
                                    <p className="text-[10px] font-black text-gray-400 uppercase tracking-widest mb-1 ml-1 group-hover:text-secondary-600 transition-colors">Digital Channel</p>
                                    <div className="flex items-center justify-between p-3 rounded-2xl bg-white border border-gray-100 hover:border-secondary-200 transition-all shadow-sm">
                                        <span className="text-sm font-bold text-dark-900 truncate max-w-[140px]">Sync required...</span>
                                        <div className="w-8 h-8 rounded-xl bg-blue-50 text-blue-600 flex items-center justify-center group-hover:bg-blue-600 group-hover:text-white transition-all">
                                            <i className="fas fa-envelope text-xs"></i>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>

                    {/* Mission Control (Actions) */}
                    <div className="bg-white/70 backdrop-blur-xl border border-white/40 shadow-soft rounded-3xl overflow-hidden fade-in border-2 border-primary-100/30">
                        <div className="p-6 border-b border-gray-100/50 bg-primary-50/30">
                            <h3 className="text-lg font-bold text-dark-900 flex items-center">
                                <i className="fas fa-bolt mr-3 text-secondary-500"></i>
                                Mission Control
                            </h3>
                        </div>
                        <div className="p-8 space-y-4">
                            {/* <button
                                onClick={() => navigate(`/leads/${id}/craigslist_post`)}
                                className="hover-lift w-full py-4 px-6 bg-gradient-to-r from-secondary-500 to-secondary-600 text-white rounded-2xl text-sm font-black flex items-center justify-center shadow-hard hover:shadow-harder transition-all group"
                            >
                                <i className="fas fa-paper-plane mr-3 group-hover:animate-pulse"></i> Post to Craigslist
                            </button> */}
                            <button
                                onClick={handleDeployCall}
                                disabled={callDeploying}
                                className="hover-lift w-full py-4 px-6 bg-gradient-to-r from-primary-600 to-indigo-700 text-white rounded-2xl text-sm font-black flex items-center justify-center shadow-hard disabled:opacity-50 disabled:cursor-not-allowed"
                            >
                                <i className={`fas ${callDeploying ? 'fa-spinner fa-spin' : 'fa-phone-alt'} mr-3`}></i> {callDeploying ? 'Deploying Call...' : 'Deploy Call'}
                            </button>
                            <button
                                onClick={() => handleActionClick('Email')}
                                className="hover-lift w-full py-4 px-6 bg-white border-2 border-primary-600 text-primary-600 rounded-2xl text-sm font-black flex items-center justify-center hover:bg-primary-50 transition-all"
                            >
                                <i className="fas fa-envelope mr-3"></i> Send Protocol
                            </button>
                            <button
                                className="hover-lift w-full py-4 px-6 bg-dark-900 text-white rounded-2xl text-sm font-black flex items-center justify-center shadow-lg"
                            >
                                <i className="fas fa-calendar-check mr-3 text-secondary-500"></i> Schedule Sync
                            </button>

                            <div className="py-4 flex items-center space-x-4">
                                <div className="h-px bg-gray-100 flex-1"></div>
                                <span className="text-[10px] font-black text-gray-300 uppercase tracking-widest">Advanced</span>
                                <div className="h-px bg-gray-100 flex-1"></div>
                            </div>

                            <button
                                onClick={() => navigate(`/leads/${id}/craigslist_post`)}
                                className="hover-lift group w-full py-4 px-6 bg-gradient-to-r from-secondary-500 to-red-600 text-white rounded-2xl text-sm font-black flex items-center justify-center shadow-md">
                                <i className="fas fa-paper-plane mr-3 group-hover:rotate-12 transition-transform"></i> Post to Craigslist
                            </button>

                            <button
                                onClick={() => {
                                    const params = new URLSearchParams({
                                        year: lead.year || '',
                                        make: lead.make || '',
                                        model: lead.model_name || lead.model || ''
                                    });
                                    navigate(`/parts_search?${params.toString()}`);
                                }}
                                className="hover-lift group w-full py-4 px-6 bg-gradient-to-r from-indigo-500 to-purple-600 text-white rounded-2xl text-sm font-black flex items-center justify-center shadow-md">
                                <i className="fas fa-tools mr-3 group-hover:rotate-12 transition-transform"></i> Search Parts
                            </button>

                            <button
                                onClick={() => navigate('/dashboard')}
                                className="hover-lift w-full py-4 px-6 bg-gray-100 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-2xl text-sm font-black flex items-center justify-center transition-all border border-transparent hover:border-red-100"
                            >
                                <i className="fas fa-power-off mr-3"></i> Terminate Lead
                            </button>
                        </div>
                    </div>

                    {/* Status Controller */}
                    <div className="bg-white/70 backdrop-blur-xl border border-white/40 shadow-soft rounded-3xl overflow-hidden fade-in">
                        <div className="p-6 border-b border-gray-100/50">
                            <h3 className="text-lg font-bold text-dark-900 flex items-center">
                                <i className="fas fa-satellite-dish mr-3 text-secondary-500"></i>
                                Lead Propulsion
                            </h3>
                        </div>
                        <div className="p-8">
                            <div className="relative">
                                <label className="block text-[10px] font-black text-gray-400 uppercase tracking-widest mb-3 ml-1">Current State</label>
                                <select
                                    value={currentStatus}
                                    onChange={(e) => setCurrentStatus(e.target.value)}
                                    className="w-full bg-gray-100/50 border border-gray-100 rounded-2xl p-4 text-sm font-bold focus:ring-2 focus:ring-primary-500 focus:outline-none transition-all appearance-none cursor-pointer"
                                >
                                    <option>New Discovery</option>
                                    <option value="Active Contact">Active Contact</option>
                                    <option>In Negotiation</option>
                                    <option>Protocol Sent</option>
                                    <option>Follow-up Required</option>
                                    <option>Target Acquired</option>
                                    <option>Mission Aborted</option>
                                </select>
                                <div className="absolute right-4 bottom-4 text-gray-400 pointer-events-none">
                                    <i className="fas fa-chevron-down text-xs"></i>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            {/* Under Construction Modal */}
            {
                showModal && (
                    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
                        <div className="absolute inset-0 bg-dark-900/60 backdrop-blur-sm" onClick={() => setShowModal(false)}></div>
                        <div className="relative bg-white rounded-[2rem] shadow-hard w-full max-w-md overflow-hidden animate-fade-in-up">
                            <div className="h-3 bg-gradient-to-r from-primary-600 via-secondary-500 to-indigo-600"></div>
                            <div className="p-8 text-center">
                                <div className="w-20 h-20 bg-primary-50 rounded-full flex items-center justify-center mx-auto mb-6">
                                    <i className="fas fa-tools text-3xl text-primary-600"></i>
                                </div>
                                <h3 className="text-2xl font-black text-dark-900 mb-2">{modalType} Systems</h3>
                                <p className="text-gray-500 font-medium leading-relaxed mb-8">
                                    The {modalType.toLowerCase()} engagement protocol is currently under active development. Our engineers are fine-tuning the AI behavioral matrices.
                                </p>
                                <button
                                    onClick={() => setShowModal(false)}
                                    className="w-full py-4 bg-dark-900 text-white rounded-2xl font-black shadow-lg hover:bg-dark-800 transition-all"
                                >
                                    Acknowledge & Return
                                </button>
                            </div>
                        </div>
                    </div>
                )
            }
            <Footer />
        </DashboardLayout >
    );
};

export default LeadDetail;
