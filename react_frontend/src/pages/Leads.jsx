import React, { useState, useEffect } from 'react';
import DashboardLayout from '../components/DashboardLayout';
import Footer from '../components/Footer';
import { useNavigate } from 'react-router-dom';
import { api } from '../services/api';

const Leads = () => {
    const navigate = useNavigate();
    const [leads, setLeads] = useState([]);
    const [loading, setLoading] = useState(true);
    const [filters, setFilters] = useState({
        search: '',
        minPrice: '',
        maxPrice: '',
        minMileage: '',
        maxMileage: ''
    });
    const [viewMode, setViewMode] = useState('grid'); // 'grid' or 'list'

    useEffect(() => {
        fetchLeads();
    }, [filters.search, filters.minPrice, filters.maxPrice, filters.minMileage, filters.maxMileage]);

    const fetchLeads = async () => {
        try {
            setLoading(true);
            const data = await api.getDataListings({
                search: filters.search,
                minPrice: filters.minPrice,
                maxPrice: filters.maxPrice,
                minMileage: filters.minMileage,
                maxMileage: filters.maxMileage,
                limit: 50 // Get more leads for the full page
            });
            setLeads(data.items || []);
        } catch (err) {
            console.error("Failed to fetch leads", err);
        } finally {
            setLoading(false);
        }
    };

    const handleFilterChange = (e) => {
        const { name, value } = e.target;
        setFilters(prev => ({ ...prev, [name]: value }));
    };

    const handleClearFilters = () => {
        setFilters({
            search: '',
            minPrice: '',
            maxPrice: '',
            minMileage: '',
            maxMileage: ''
        });
    };

    return (
        <DashboardLayout>
            <div className="min-h-screen bg-slate-50/50">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
                    {/* Page Header */}
                    <div className="mb-6 fade-in">
                        <div className="flex flex-wrap items-center justify-between gap-4">
                            <div>
                                <div className="flex items-center gap-2.5 mb-1">
                                    <div className="w-8 h-8 bg-primary-600 rounded-lg flex items-center justify-center text-white shadow-sm">
                                        <i className="fas fa-users text-sm"></i>
                                    </div>
                                    <h1 className="text-2xl font-extrabold text-gray-900 tracking-tight font-display">All Leads</h1>
                                </div>
                                <p className="text-[10px] font-black text-gray-400 uppercase tracking-widest pl-0.5">
                                    {loading ? 'Scanning Records...' : `${leads.length} active opportunities identified`}
                                </p>
                            </div>
                            <div className="flex items-center space-x-3">
                                <div className="flex items-center bg-white/80 border border-gray-200 rounded-xl overflow-hidden shadow-sm backdrop-blur-md">
                                    <button
                                        onClick={() => setViewMode('grid')}
                                        className={`px-3 py-1.5 text-[10px] font-black uppercase tracking-wider transition-all ${viewMode === 'grid'
                                            ? 'bg-primary-600 text-white'
                                            : 'text-gray-500 hover:bg-gray-50'
                                            }`}
                                    >
                                        <i className="fas fa-th mr-1.5"></i>Grid
                                    </button>
                                    <button
                                        onClick={() => setViewMode('list')}
                                        className={`px-3 py-1.5 text-[10px] font-black uppercase tracking-wider transition-all ${viewMode === 'list'
                                            ? 'bg-primary-600 text-white'
                                            : 'text-gray-500 hover:bg-gray-50'
                                            }`}
                                    >
                                        <i className="fas fa-list mr-1.5"></i>List
                                    </button>
                                </div>
                            </div>
                        </div>

                        {/* Filters */}
                        <div className="bg-white/80 backdrop-blur-md border border-gray-200/50 shadow-sm rounded-2xl p-4 mb-6 fade-in">
                            <div className="flex flex-wrap items-center gap-3">
                                <div className="flex-1 min-w-[180px]">
                                    <div className="relative group">
                                        <i className="fas fa-search absolute left-3.5 top-1/2 -translate-y-1/2 text-gray-400 text-xs group-focus-within:text-primary-500 transition-colors"></i>
                                        <input
                                            type="text"
                                            name="search"
                                            value={filters.search}
                                            onChange={handleFilterChange}
                                            placeholder="Search by make, model, location..."
                                            className="w-full pl-9 pr-4 py-2 bg-gray-50/50 border border-gray-200 rounded-xl text-xs font-semibold focus:ring-2 focus:ring-primary-500/10 focus:border-primary-400 focus:outline-none transition-all hover:border-gray-300"
                                        />
                                    </div>
                                </div>

                                <div className="flex items-center bg-gray-50/50 border border-gray-200 rounded-xl px-2.5 py-1.5 transition-all hover:border-gray-300">
                                    <span className="text-gray-400 text-[8px] px-1.5 uppercase font-black tracking-tighter">Price</span>
                                    <input
                                        name="minPrice"
                                        value={filters.minPrice}
                                        onChange={handleFilterChange}
                                        type="number"
                                        placeholder="Min"
                                        className="w-16 bg-transparent py-0.5 text-[11px] font-bold text-gray-700 focus:outline-none placeholder:text-gray-300"
                                    />
                                    <span className="text-gray-300 px-0.5 text-[10px]">-</span>
                                    <input
                                        name="maxPrice"
                                        value={filters.maxPrice}
                                        onChange={handleFilterChange}
                                        type="number"
                                        placeholder="Max"
                                        className="w-16 bg-transparent py-0.5 text-[11px] font-bold text-gray-700 focus:outline-none placeholder:text-gray-300"
                                    />
                                </div>

                                <div className="flex items-center bg-gray-50/50 border border-gray-200 rounded-xl px-2.5 py-1.5 transition-all hover:border-gray-300">
                                    <span className="text-gray-400 text-[8px] px-1.5 uppercase font-black tracking-tighter">Miles</span>
                                    <input
                                        name="minMileage"
                                        value={filters.minMileage}
                                        onChange={handleFilterChange}
                                        type="number"
                                        placeholder="Min"
                                        className="w-14 bg-transparent py-0.5 text-[11px] font-bold text-gray-700 focus:outline-none placeholder:text-gray-300"
                                    />
                                    <span className="text-gray-300 px-0.5 text-[10px]">-</span>
                                    <input
                                        name="maxMileage"
                                        value={filters.maxMileage}
                                        onChange={handleFilterChange}
                                        type="number"
                                        placeholder="Max"
                                        className="w-14 bg-transparent py-0.5 text-[11px] font-bold text-gray-700 focus:outline-none placeholder:text-gray-300"
                                    />
                                </div>

                                {(filters.search || filters.minPrice || filters.maxPrice || filters.minMileage || filters.maxMileage) && (
                                    <button
                                        onClick={handleClearFilters}
                                        className="px-3 py-1.5 bg-gray-100 text-gray-500 rounded-xl text-[10px] font-black uppercase tracking-wider hover:bg-gray-200 transition-all ml-auto"
                                    >
                                        <i className="fas fa-times mr-1.5 text-[8px]"></i>Clear
                                    </button>
                                )}
                            </div>
                        </div>

                        {/* Leads Display */}
                        {loading ? (
                            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                                {[1, 2, 3, 4, 5, 6].map(i => (
                                    <div key={i} className="bg-white/40 backdrop-blur-md border border-gray-200/50 rounded-2xl p-4 h-64 animate-pulse">
                                        <div className="h-32 bg-gray-200/50 rounded-xl mb-4"></div>
                                        <div className="h-4 bg-gray-200/50 rounded w-3/4 mb-2"></div>
                                        <div className="h-3 bg-gray-200/50 rounded w-1/2"></div>
                                    </div>
                                ))}
                            </div>
                        ) : leads.length === 0 ? (
                            <div className="bg-white/80 backdrop-blur-md border border-gray-200/50 shadow-sm rounded-2xl p-12 text-center">
                                <i className="fas fa-inbox text-5xl text-gray-200 mb-4"></i>
                                <h3 className="text-lg font-extrabold text-gray-800 mb-1 font-display">No leads identified</h3>
                                <p className="text-xs text-gray-400 font-bold uppercase tracking-wider">Try adjusting filter parameters</p>
                            </div>
                        ) : viewMode === 'grid' ? (
                            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                                {leads.map((lead) => (
                                    <div
                                        key={lead._id}
                                        onClick={() => navigate(`/leads/${lead._id}`)}
                                        className="bg-white/80 backdrop-blur-md border border-gray-200/50 shadow-sm rounded-2xl overflow-hidden hover:shadow-md transition-all duration-300 cursor-pointer group hover:-translate-y-1"
                                    >
                                        <div className="h-40 bg-gray-200 relative overflow-hidden">
                                            <img
                                                src={lead.image_url}
                                                alt={lead.title}
                                                className="w-full h-full object-cover group-hover:scale-110 transition-transform duration-700"
                                            />
                                            <div className="absolute top-3 left-3 flex space-x-1.5">
                                                <span className="bg-emerald-500 text-white text-[8px] px-2 py-0.5 rounded-md font-black tracking-wider shadow-sm">LIVE</span>
                                                <span className={`text-white text-[8px] px-2 py-0.5 rounded-md font-black tracking-wider shadow-sm ${lead.is_contacted ? 'bg-primary-600' : 'bg-rose-600'}`}>
                                                    {lead.is_contacted ? "Contacted" : "New Entry"}
                                                </span>
                                            </div>
                                            <div className="absolute bottom-3 right-3 bg-white/90 backdrop-blur-md px-2.5 py-1 rounded-lg text-gray-900 font-extrabold text-[11px] shadow-sm border border-gray-100">
                                                {lead.price}
                                            </div>
                                        </div>
                                        <div className="p-4">
                                            <h3 className="text-sm font-extrabold text-gray-800 mb-1 truncate font-display">{lead.title}</h3>
                                            <p className="text-gray-400 text-[10px] font-bold flex items-center mb-3">
                                                <i className="fas fa-map-marker-alt mr-1.5 text-primary-400 opacity-70"></i>
                                                {lead.location || lead.State}
                                            </p>
                                            <div className="flex items-center justify-between">
                                                <span className="text-[9px] bg-gray-100/50 text-gray-500 px-2 py-0.5 rounded-md font-bold uppercase tracking-tighter">
                                                    {lead.post_time}
                                                </span>
                                                {(lead.odometer_miles || lead.Mileage || lead.mileage) && (
                                                    <span className="text-[9px] bg-blue-50/50 text-blue-500 px-2 py-0.5 rounded-md font-bold">
                                                        <i className="fas fa-tachometer-alt mr-1"></i>
                                                        {lead.odometer_miles || lead.Mileage || lead.mileage} mi
                                                    </span>
                                                )}
                                            </div>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        ) : (
                            <div className="bg-white/80 backdrop-blur-md border border-gray-200/50 shadow-sm rounded-2xl overflow-hidden">
                                <div className="divide-y divide-gray-100/50">
                                    {leads.map((lead) => (
                                        <div
                                            key={lead._id}
                                            onClick={() => navigate(`/leads/${lead._id}`)}
                                            className="flex items-center gap-4 p-3.5 hover:bg-primary-50/30 transition-all cursor-pointer group"
                                        >
                                            <div className="h-14 w-20 flex-shrink-0 relative">
                                                <img
                                                    src={lead.image_url}
                                                    alt={lead.title}
                                                    className="h-full w-full object-cover rounded-xl border border-gray-100 shadow-sm transition-all"
                                                />
                                            </div>
                                            <div className="flex-1 min-w-0">
                                                <h3 className="text-sm font-extrabold text-gray-800 truncate font-display leading-tight">{lead.title}</h3>
                                                <div className="flex items-center gap-2 mt-1.5">
                                                    <p className="text-[10px] text-gray-400 font-bold flex items-center">
                                                        <i className="fas fa-map-marker-alt mr-1 text-primary-400 opacity-60"></i>
                                                        {lead.location || lead.State}
                                                    </p>
                                                    <span className="w-1 h-1 rounded-full bg-gray-200"></span>
                                                    <span className="text-[9px] text-gray-500 font-bold uppercase tracking-tighter">
                                                        {lead.post_time}
                                                    </span>
                                                </div>
                                                <div className="flex items-center gap-2 mt-1.5">
                                                    {(lead.odometer_miles || lead.Mileage || lead.mileage) && (
                                                        <span className="text-[8px] bg-blue-50/50 text-blue-500 px-2 py-0.5 rounded-md font-black tracking-wider uppercase">
                                                            {lead.odometer_miles || lead.Mileage || lead.mileage} mi
                                                        </span>
                                                    )}
                                                    <span className={`text-[8px] px-2 py-0.5 rounded-md font-black tracking-wider uppercase ${lead.is_contacted ? 'bg-primary-50 text-primary-600' : 'bg-rose-50 text-rose-600'}`}>
                                                        {lead.is_contacted ? "Contacted" : "New Entry"}
                                                    </span>
                                                </div>
                                            </div>
                                            <div className="flex items-center gap-5">
                                                <div className="text-lg font-black text-gray-900 font-display">{lead.price}</div>
                                                <button className="px-3.5 py-1.5 bg-gray-900 text-white rounded-lg text-xs font-black uppercase tracking-widest hover:bg-primary-600 transition-all shadow-sm">
                                                    Review
                                                </button>
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            </div>
                        )}
                    </div>
                </div>
            </div>
            <Footer />
        </DashboardLayout>
    );
};

export default Leads;
