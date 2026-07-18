import React, { useState, useEffect } from "react";
import DashboardLayout from "../components/DashboardLayout";
import { api } from "../services/api";
import Footer from "../components/Footer";

const Dashboard = () => {
    const [stats, setStats] = useState(null);
    const [feedData, setFeedData] = useState([]);
    const [loading, setLoading] = useState(true);
    const [statsLoading, setStatsLoading] = useState(true);
    const [activeIndex, setActiveIndex] = useState(0);
    const [filters, setFilters] = useState({
        search: "",
        location: "All Locations",
        model: "All Models",
        minPrice: "",
        maxPrice: "",
        minMileage: "",
        maxMileage: ""
    });

    // Fetch Stats
    useEffect(() => {
        const fetchStats = async () => {
            try {
                setStatsLoading(true);
                const data = await api.getDashboardStats();
                setStats(data);
            } catch (err) {
                console.error("Failed to fetch stats", err);
            } finally {
                setStatsLoading(false);
            }
        };
        fetchStats();
    }, []);

    // Fetch Listings Feed
    useEffect(() => {
        const fetchListings = async () => {
            try {
                setLoading(true);
                const data = await api.getDataListings({
                    search: filters.search,
                    minPrice: filters.minPrice,
                    maxPrice: filters.maxPrice,
                    minMileage: filters.minMileage,
                    maxMileage: filters.maxMileage
                });
                setFeedData(data.items || []);
                setActiveIndex(0); // Reset carousel on data change
            } catch (err) {
                console.error("Failed to fetch listings", err);
            } finally {
                setLoading(false);
            }
        };
        fetchListings();
    }, [filters.search, filters.minPrice, filters.maxPrice, filters.minMileage, filters.maxMileage]);

    // Carousel auto-rotate
    useEffect(() => {
        if (feedData.length > 0) {
            const interval = setInterval(() => {
                setActiveIndex((prev) => (prev + 1) % feedData.length);
            }, 5000);
            return () => clearInterval(interval);
        }
    }, [feedData.length]);

    const handleNext = () => setActiveIndex((prev) => (prev + 1) % feedData.length);
    const handlePrev = () => setActiveIndex((prev) => (prev - 1 + feedData.length) % feedData.length);

    const handleFilterChange = (e) => {
        const { name, value } = e.target;
        setFilters(prev => ({ ...prev, [name]: value }));
    };

    const handleUpdateFeed = (e) => {
        e.preventDefault();
        // Trigger a refresh by slightly updating search if needed, or simply let the dependency array handle it
        // We ensure location and model are part of the search string if they are selected
        const locationPart = filters.location !== "All Locations" ? filters.location : "";
        const modelPart = filters.model !== "All Models" ? filters.model : "";
        const combinedSearch = [locationPart, modelPart].filter(Boolean).join(" ");
        setFilters(prev => ({ ...prev, search: combinedSearch }));
    };

    const handleToggleFavorite = async (e, leadId) => {
        e.stopPropagation();
        try {
            await api.toggleFavorite(leadId);
            // Refresh feed and stats
            const [newStats, newData] = await Promise.all([
                api.getDashboardStats(),
                api.getDataListings({
                    search: filters.search,
                    minPrice: filters.minPrice,
                    maxPrice: filters.maxPrice,
                    minMileage: filters.minMileage,
                    maxMileage: filters.maxMileage
                })
            ]);
            setStats(newStats);
            setFeedData(newData.items || []);
        } catch (err) {
            console.error("Failed to toggle favorite", err);
        }
    };

    if (statsLoading && !stats) {
        return (
            <div className="flex h-screen flex-col items-center justify-center bg-gray-50/50 space-y-6">
                <div className="w-16 h-16 border-4 border-primary-100 border-t-primary-600 rounded-full animate-spin"></div>
                <p className="text-2xl font-black gradient-text animate-pulse font-display tracking-tight">Syncing Intelligence...</p>
            </div>
        );
    }

    return (
        <DashboardLayout>
            {/* Stats Section */}
            <section className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-2 gap-4 mb-8 max-w-5xl mx-auto">
                <StatCard
                    title="Leads Today"
                    value={stats?.leads_today || 0}
                    icon="fas fa-plus"
                    color="indigo"
                    growth={stats?.leads_today_growth || "+0%"}
                    positive={true}
                    subtext="from last month"
                />
                <StatCard
                    title="Contacts Made"
                    value={stats?.contacts_made || 0}
                    icon="fas fa-phone-alt"
                    color="slate"
                    growth={stats?.contacts_growth || "+0%"}
                    positive={true}
                    subtext="vs last week"
                />
            </section>

            {/* Real-time Lead Feed */}
            <div className="flex justify-center mb-8">
                <div className="w-full max-w-6xl">
                    <div className="bg-white/80 backdrop-blur-2xl border border-white/60 shadow-soft rounded-3xl overflow-hidden fade-in">
                        {/* Header with Filters */}
                        <div className="p-6 border-b border-gray-100/50 flex flex-wrap justify-between items-center gap-4">
                            <div className="flex items-center">
                                <div className="w-1.5 h-8 bg-primary-600 rounded-full mr-4 shadow-sm shadow-primary-200"></div>
                                <h3 className="text-xl font-extrabold text-dark-900 font-display tracking-tight">Real-time Lead Feed</h3>
                            </div>
                            <div className="flex items-center gap-4">
                                {/* Filters */}
                                <form className="flex flex-wrap gap-3 items-center" onSubmit={handleUpdateFeed}>
                                    <div className="relative group">
                                        <select
                                            name="location"
                                            value={filters.location}
                                            onChange={handleFilterChange}
                                            className="bg-gray-50/50 border border-gray-200 hover:border-primary-300 rounded-2xl px-5 py-2.5 text-sm font-medium focus:outline-none focus:ring-4 focus:ring-primary-500/10 transition-all cursor-pointer appearance-none pr-10"
                                        >
                                            <option>All Locations</option>
                                            <option>San Francisco</option>
                                            <option>Los Angeles</option>
                                            <option>Sacramento</option>
                                        </select>
                                        <i className="fas fa-chevron-down absolute right-4 top-1/2 -translate-y-1/2 text-[10px] text-gray-400 pointer-events-none group-hover:text-primary-500 transition-colors"></i>
                                    </div>

                                    <div className="relative group">
                                        <select
                                            name="model"
                                            value={filters.model}
                                            onChange={handleFilterChange}
                                            className="bg-gray-50/50 border border-gray-200 hover:border-primary-300 rounded-2xl px-5 py-2.5 text-sm font-medium focus:outline-none focus:ring-4 focus:ring-primary-500/10 transition-all cursor-pointer appearance-none pr-10"
                                        >
                                            <option>All Models</option>
                                            <option>Toyota</option>
                                            <option>Honda</option>
                                            <option>Ford</option>
                                            <option>Tesla</option>
                                        </select>
                                        <i className="fas fa-chevron-down absolute right-4 top-1/2 -translate-y-1/2 text-[10px] text-gray-400 pointer-events-none group-hover:text-primary-500 transition-colors"></i>
                                    </div>

                                    <div className="flex items-center bg-gray-50/50 border border-gray-200 hover:border-primary-300 rounded-2xl px-1.5 transition-all focus-within:ring-4 focus-within:ring-primary-500/10 focus-within:border-primary-300">
                                        <span className="text-gray-400 text-xs px-2 font-bold">$</span>
                                        <input
                                            name="minPrice"
                                            value={filters.minPrice}
                                            onChange={handleFilterChange}
                                            type="number"
                                            placeholder="Min"
                                            className="w-16 bg-transparent py-2.5 text-sm font-semibold focus:outline-none placeholder:text-gray-400"
                                        />
                                        <span className="text-gray-300 px-1">/</span>
                                        <input
                                            name="maxPrice"
                                            value={filters.maxPrice}
                                            onChange={handleFilterChange}
                                            type="number"
                                            placeholder="Max"
                                            className="w-16 bg-transparent py-2.5 text-sm font-semibold focus:outline-none placeholder:text-gray-400"
                                        />
                                    </div>

                                    <div className="flex items-center bg-gray-50/50 border border-gray-200 hover:border-primary-300 rounded-2xl px-1.5 transition-all focus-within:ring-4 focus-within:ring-primary-500/10 focus-within:border-primary-300">
                                        <i className="fas fa-tachometer-alt text-gray-400 text-[10px] px-2 font-bold"></i>
                                        <input
                                            name="minMileage"
                                            value={filters.minMileage}
                                            onChange={handleFilterChange}
                                            type="number"
                                            placeholder="Min"
                                            className="w-16 bg-transparent py-2.5 text-sm font-semibold focus:outline-none placeholder:text-gray-400"
                                        />
                                        <span className="text-gray-300 px-1">/</span>
                                        <input
                                            name="maxMileage"
                                            value={filters.maxMileage}
                                            onChange={handleFilterChange}
                                            type="number"
                                            placeholder="Max"
                                            className="w-16 bg-transparent py-2.5 text-sm font-semibold focus:outline-none placeholder:text-gray-400"
                                        />
                                    </div>
                                    <button type="submit" className="bg-dark-900 text-white px-8 py-2.5 rounded-2xl text-sm font-bold shadow-soft hover:bg-primary-600 hover:shadow-hard transition-all transform active:scale-[0.98]">
                                        Update Feed
                                    </button>
                                </form>

                                <div className="h-8 w-[1px] bg-gray-200 mx-2 hidden lg:block"></div>

                                <div className="flex items-center bg-emerald-50 px-4 py-2 rounded-2xl border border-emerald-100/50">
                                    <span className="bg-emerald-500 w-2 h-2 rounded-full mr-3 animate-pulse shadow-sm shadow-emerald-200"></span>
                                    <span className="text-[11px] font-extrabold text-emerald-700 uppercase tracking-widest font-display">Live Sync</span>
                                </div>
                            </div>
                        </div>

                        {/* Carousel */}
                        <div className="p-8">
                            {loading ? (
                                <div className="h-[480px] flex items-center justify-center bg-gray-50/30 rounded-xl italic text-gray-400">Updating feed...</div>
                            ) : feedData.length > 0 ? (
                                <>
                                    <div className="relative h-[480px] w-full max-w-3xl mx-auto" style={{ perspective: "2000px" }}>
                                        {feedData.map((item, index) => {
                                            const isActive = index === activeIndex;
                                            const isNext = index === (activeIndex + 1) % feedData.length;
                                            const isPrev = index === (activeIndex - 1 + feedData.length) % feedData.length;

                                            let style = {
                                                transition: "all 0.7s cubic-bezier(0.4, 0, 0.2, 1)",
                                                transform: "translateZ(-300px) scale(0.7)",
                                                opacity: 0,
                                                pointerEvents: "none",
                                                filter: "blur(8px)",
                                                zIndex: 0,
                                                position: "absolute",
                                                inset: 0
                                            };

                                            if (isActive) {
                                                style = {
                                                    ...style,
                                                    transform: "translateZ(0) scale(1)",
                                                    opacity: 1,
                                                    pointerEvents: "auto",
                                                    filter: "blur(0)",
                                                    boxShadow: "0 25px 50px -12px rgba(0, 0, 0, 0.25)",
                                                    zIndex: 20
                                                };
                                            } else if (isNext) {
                                                style = {
                                                    ...style,
                                                    transform: window.innerWidth > 768
                                                        ? "translateX(50%) translateZ(-300px) rotateY(-30deg) scale(0.8)"
                                                        : "translateX(20%) translateZ(-300px) scale(0.7)",
                                                    opacity: 0.4,
                                                    zIndex: 10,
                                                    filter: "blur(2px)"
                                                };
                                            } else if (isPrev) {
                                                style = {
                                                    ...style,
                                                    transform: window.innerWidth > 768
                                                        ? "translateX(-50%) translateZ(-300px) rotateY(30deg) scale(0.8)"
                                                        : "translateX(-20%) translateZ(-300px) scale(0.7)",
                                                    opacity: 0.4,
                                                    zIndex: 10,
                                                    filter: "blur(2px)"
                                                };
                                            }

                                            return (
                                                <div
                                                    key={item._id}
                                                    className="bg-white rounded-3xl shadow-hard overflow-hidden cursor-pointer hover:shadow-harder transition-all border border-gray-100/50"
                                                    style={style}
                                                    onClick={() => window.location.href = `/leads/${item._id}`}
                                                >
                                                    <div className="h-52 bg-gray-200 relative overflow-hidden group/card">
                                                        <img src={item.image_url} alt={item.title} className="w-full h-full object-cover transition-transform duration-1000 group-hover/card:scale-110" />
                                                        <div className="absolute top-4 left-4 flex space-x-2 pointer-events-none">
                                                            <span className="bg-emerald-500 text-white text-[10px] px-2.5 py-1 rounded-lg font-[800] tracking-wider shadow-lg shadow-emerald-500/20 uppercase font-display">LIVE</span>
                                                            <span className={`text-white text-[10px] px-2.5 py-1 rounded-lg font-[800] tracking-wider shadow-lg uppercase font-display ${item.is_contacted ? 'bg-primary-600 shadow-primary-500/20' : 'bg-red-500 shadow-red-500/20'}`}>
                                                                {item.is_contacted ? "Contacted" : "Action Needed"}
                                                            </span>
                                                        </div>
                                                        <button
                                                            onClick={(e) => handleToggleFavorite(e, item._id)}
                                                            className={`absolute top-4 right-4 w-10 h-10 rounded-xl backdrop-blur-xl flex items-center justify-center transition-all shadow-lg z-10 ${item.is_favorite ? 'bg-red-500 text-white' : 'bg-white/90 text-gray-400 hover:text-red-500 border border-white/50'}`}
                                                        >
                                                            <i className={`${item.is_favorite ? 'fas' : 'far'} fa-heart text-lg`}></i>
                                                        </button>
                                                        <div className="absolute bottom-4 right-4 bg-dark-900/90 backdrop-blur-md px-4 py-1.5 rounded-xl text-white font-black text-base shadow-xl font-display">
                                                            {item.price}
                                                        </div>
                                                    </div>
                                                    <div className="p-6">
                                                        <h4 className="text-2xl font-bold text-dark-900 mb-1 font-display tracking-tight leading-tight">{item.title}</h4>
                                                        <p className="text-gray-500 font-semibold flex items-center mb-4 text-xs">
                                                            <div className="w-6 h-6 rounded-lg bg-primary-50 flex items-center justify-center mr-2">
                                                                <i className="fas fa-map-marker-alt text-primary-500 text-[9px]"></i>
                                                            </div>
                                                            {item.location || item.State}
                                                        </p>
                                                        <div className="flex flex-wrap gap-2 mb-4">
                                                            <span className="text-[9px] bg-slate-50 text-slate-500 px-2 py-1 rounded-lg font-bold tracking-tight uppercase border border-slate-100">{item.post_time}</span>
                                                            <span className="text-[9px] bg-slate-50 text-slate-500 px-2 py-1 rounded-lg font-bold tracking-tight uppercase border border-slate-100">{item.Condition || "Used"}</span>
                                                            {(item.odometer_miles || item.Mileage || item.mileage) && (
                                                                <span className="text-[9px] bg-primary-50 text-primary-700 px-2 py-1 rounded-lg font-extrabold tracking-tight uppercase border border-primary-100/50">
                                                                    <i className="fas fa-tachometer-alt mr-1"></i>
                                                                    {item.odometer_miles || item.Mileage || item.mileage} miles
                                                                </span>
                                                            )}
                                                        </div>
                                                        <p className="text-gray-600 line-clamp-2 text-xs leading-relaxed font-medium opacity-80">{item.description || "No description available for this lucky find."}</p>
                                                    </div>
                                                </div>
                                            );
                                        })}

                                        <button onClick={(e) => { e.stopPropagation(); handlePrev(); }} className="absolute left-2 top-1/2 -translate-y-1/2 bg-white/80 backdrop-blur-md rounded-full p-4 shadow-hard z-30 hover:bg-white hover:scale-110 transition-all text-dark-900">
                                            <i className="fas fa-chevron-left"></i>
                                        </button>
                                        <button onClick={(e) => { e.stopPropagation(); handleNext(); }} className="absolute right-2 top-1/2 -translate-y-1/2 bg-white/80 backdrop-blur-md rounded-full p-4 shadow-hard z-30 hover:bg-white hover:scale-110 transition-all text-dark-900">
                                            <i className="fas fa-chevron-right"></i>
                                        </button>
                                    </div>

                                    {/* Indicators */}
                                    <div className="flex justify-center mt-8 space-x-2">
                                        {feedData.map((_, index) => (
                                            <div
                                                key={index}
                                                onClick={() => setActiveIndex(index)}
                                                className={`w-2 h-2 rounded-full cursor-pointer transition-all duration-300 ${index === activeIndex ? "bg-primary-600 w-8" : "bg-gray-300 hover:bg-gray-400"}`}
                                            ></div>
                                        ))}
                                    </div>
                                </>
                            ) : (
                                <div className="h-[480px] flex flex-col items-center justify-center bg-gray-50/30 rounded-xl space-y-4">
                                    <div className="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center text-gray-400 text-2xl">
                                        <i className="fas fa-search"></i>
                                    </div>
                                    <p className="text-gray-500 font-medium">No results match your current filters.</p>
                                    <button
                                        onClick={() => setFilters({
                                            search: "",
                                            location: "All Locations",
                                            model: "All Models",
                                            minPrice: "",
                                            maxPrice: "",
                                            minMileage: "",
                                            maxMileage: ""
                                        })}
                                        className="text-primary-600 font-bold hover:underline"
                                    >Clear all filters</button>
                                </div>
                            )}
                        </div>
                    </div>
                </div>
            </div>

            {/* High Priority Leads & Calls */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
                {/* High Priority */}
                <div className="bg-white/80 backdrop-blur-2xl border border-white/60 shadow-soft rounded-3xl overflow-hidden fade-in-up">
                    <div className="p-6 border-b border-gray-100/50 flex justify-between items-center bg-gradient-to-r from-gray-50/50 to-transparent">
                        <h3 className="text-lg font-extrabold text-dark-900 flex items-center font-display tracking-tight">
                            <div className="w-8 h-8 rounded-xl bg-amber-50 flex items-center justify-center mr-3 shadow-sm border border-amber-100/50">
                                <i className="fas fa-star text-amber-500 text-xs"></i>
                            </div>
                            Favorite Leads
                        </h3>
                        <span className="text-[9px] font-black text-primary-600 bg-white px-3 py-1.5 rounded-xl uppercase tracking-widest border border-primary-100 shadow-sm font-display">Priority</span>
                    </div>
                    <div className="p-6 space-y-6">
                        {stats?.favorite_leads?.length > 0 ? stats.favorite_leads.map((lead, i) => (
                            <div
                                key={i}
                                className="group/fav cursor-pointer"
                                onClick={() => window.location.href = `/leads/${lead.id}`}
                            >
                                <div className="flex justify-between items-end mb-2">
                                    <span className="text-sm font-bold text-dark-900 group-hover/fav:text-primary-600 transition-colors font-display tracking-tight">{lead.name}</span>
                                    <span className="text-[10px] font-black text-primary-600 bg-primary-50 px-2 py-0.5 rounded-lg border border-primary-100/50">{lead.score} Match</span>
                                </div>
                                <div className="w-full bg-gray-100/50 rounded-full h-2 overflow-hidden border border-gray-200/30">
                                    <div
                                        style={{ width: lead.score }}
                                        className="bg-gradient-to-r from-primary-400 via-primary-600 to-indigo-600 h-full rounded-full transition-all duration-1000 shadow-sm"
                                    ></div>
                                </div>
                            </div>
                        )) : (
                            <div className="text-center py-8">
                                <div className="w-16 h-16 bg-gray-50 rounded-full flex items-center justify-center mx-auto mb-4 border border-gray-100">
                                    <i className="far fa-star text-gray-300 text-xl"></i>
                                </div>
                                <p className="text-gray-400 font-semibold text-xs italic">No favorite leads yet.</p>
                            </div>
                        )}
                    </div>
                </div>

                {/* Recent Calls */}
                <div className="bg-white/80 backdrop-blur-2xl border border-white/60 shadow-soft rounded-3xl overflow-hidden fade-in-up">
                    <div className="p-6 border-b border-gray-100/50 bg-gradient-to-r from-gray-50/50 to-transparent">
                        <h3 className="text-lg font-extrabold text-dark-900 flex items-center font-display tracking-tight">
                            <div className="w-8 h-8 rounded-xl bg-indigo-50 flex items-center justify-center mr-3 shadow-sm border border-indigo-100/50">
                                <i className="fas fa-phone-alt text-indigo-500 text-xs"></i>
                            </div>
                            Recent Activity
                        </h3>
                    </div>
                    <div className="p-6 space-y-4">
                        {stats?.recent_calls?.length > 0 ? stats.recent_calls.map((call, i) => (
                            <div
                                key={i}
                                className="flex items-center p-4 rounded-2xl bg-gray-50/30 hover:bg-white transition-all border border-transparent hover:border-gray-100 relative group cursor-pointer hover:shadow-hard"
                                onClick={() => window.location.href = `/calls/${call.id}`}
                            >
                                <div className={`w-12 h-12 ${call.status === 'missed' ? 'bg-rose-100 text-rose-600 shadow-rose-200/50' : 'bg-slate-100 text-slate-600 shadow-slate-200/50'} rounded-xl flex items-center justify-center mr-4 group-hover:scale-110 transition-all shadow-lg border border-white`}>
                                    <i className={`fas ${call.status === 'missed' ? 'fa-phone-slash' : 'fa-phone-alt'} text-base`}></i>
                                </div>
                                <div className="flex-1 truncate pr-2">
                                    <p className="text-sm font-bold text-dark-900 truncate leading-tight tracking-tight font-display">{call.title}</p>
                                    <p className="text-[11px] text-gray-400 font-bold mt-1 tracking-wider uppercase font-display">{call.time}</p>
                                </div>
                                <div className="w-8 h-8 rounded-lg bg-white border border-gray-100 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity shadow-sm">
                                    <i className="fas fa-chevron-right text-gray-300 text-[10px]"></i>
                                </div>
                            </div>
                        )) : (
                            <div className="text-center py-8">
                                <div className="w-16 h-16 bg-gray-50 rounded-full flex items-center justify-center mx-auto mb-4 border border-gray-100">
                                    <i className="fas fa-history text-gray-300 text-xl"></i>
                                </div>
                                <p className="text-gray-400 font-semibold text-xs italic">No recent activity found.</p>
                            </div>
                        )}
                    </div>
                </div>
            </div>

            {/* Operations Hub (Quick Actions) */}
            {/* <div className="bg-white/70 backdrop-blur-xl border border-white/40 shadow-soft rounded-3xl overflow-hidden fade-in mb-12">
                <div className="p-6 border-b border-gray-100/50 flex items-center justify-between">
                    <h3 className="text-lg font-bold text-dark-900 flex items-center">
                        <i className="fas fa-layer-group mr-2 text-primary-500"></i> Operations Hub
                    </h3>
                    <div className="hidden lg:flex space-x-2">
                        <span className="w-2 h-2 rounded-full bg-green-500"></span>
                        <span className="w-2 h-2 rounded-full bg-blue-500"></span>
                        <span className="w-2 h-2 rounded-full bg-indigo-500"></span>
                    </div>
                </div>
                <div className="p-8 grid grid-cols-1 md:grid-cols-3 gap-6">
                    <ActionButton icon="fas fa-plus" title="New Listing" color="from-primary-600 to-blue-700" />
                    <ActionButton icon="fas fa-phone" title="Outbound Call" color="from-secondary-500 to-red-600" />
                    <ActionButton icon="fas fa-envelope" title="Broadcast" color="from-indigo-500 to-primary-600" />
                </div>
            </div> */}

            {/* Full Width Footer */}
            <Footer />
        </DashboardLayout>
    );
};

const StatCard = ({ title, value, icon, color, growth, positive, subtext }) => {
    const colorClasses = {
        indigo: "bg-indigo-600 shadow-indigo-200",
        slate: "bg-slate-800 shadow-slate-300",
        emerald: "bg-emerald-600 shadow-emerald-200",
        amber: "bg-amber-500 shadow-amber-200"
    };

    return (
        <div className="bg-white/80 backdrop-blur-2xl border border-white/60 shadow-soft p-6 rounded-3xl hover:-translate-y-1 transition-all duration-500 hover:shadow-hard group border-b-2 border-b-transparent hover:border-b-primary-500">
            <div className="flex justify-between items-start">
                <div>
                    <p className="text-gray-400 text-[10px] font-extrabold uppercase tracking-widest font-display mb-1">{title}</p>
                    <h3 className="text-4xl font-extrabold text-dark-900 font-display tracking-tight">{value}</h3>
                </div>
                <div className={`w-12 h-12 ${colorClasses[color]} rounded-2xl flex items-center justify-center text-white shadow-2xl group-hover:scale-110 group-hover:rotate-6 transition-all duration-500`}>
                    <i className={`${icon} text-xl`}></i>
                </div>
            </div>
            <div className="mt-4 flex items-center">
                <div className={`flex items-center px-2.5 py-1 rounded-xl text-[10px] font-[900] tracking-tight ${positive ? "bg-emerald-50 text-emerald-600 border border-emerald-100" : "bg-rose-50 text-rose-600 border border-rose-100"}`}>
                    <i className={`fas fa-arrow-${positive ? "up" : "down"} mr-1.5`}></i> {growth}
                </div>
                <span className="text-gray-400 text-[10px] font-bold ml-3 tracking-tight opacity-60">
                    <span className="capitalize">{subtext}</span>
                </span>
            </div>
        </div>
    );
};

const ActionButton = ({ icon, title, color }) => (
    <button className={`group py-6 px-4 bg-gradient-to-br ${color} text-white rounded-3xl text-sm font-[900] flex flex-col items-center justify-center space-y-4 shadow-soft hover:-translate-y-1 transition-all hover:shadow-harder relative overflow-hidden uppercase tracking-widest font-display`}>
        <div className="absolute inset-0 bg-white/10 opacity-0 group-hover:opacity-100 transition-opacity"></div>
        <div className="w-16 h-16 bg-white/20 rounded-2xl flex items-center justify-center group-hover:scale-110 group-hover:rotate-12 transition-all duration-500 shadow-inner">
            <i className={`${icon} text-3xl`}></i>
        </div>
        <span className="relative z-10">{title}</span>
    </button>
);

export default Dashboard;

