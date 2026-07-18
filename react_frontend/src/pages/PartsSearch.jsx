import React, { useState, useEffect } from 'react';
import { useLocation } from 'react-router-dom';
import DashboardLayout from '../components/DashboardLayout';
import Footer from '../components/Footer';
import { api } from '../services/api';
import './PartsSearch.css';

const PartsSearch = () => {
    const location = useLocation();
    const [formData, setFormData] = useState({
        year: '',
        make: '',
        model: '',
        category: '',
        subcategory: '',
        postal_code: ''
    });

    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');
    const [years, setYears] = useState([]);
    const [makes, setMakes] = useState([]);
    const [models, setModels] = useState([]);
    const [categories, setCategories] = useState([]);
    const [subcategories, setSubcategories] = useState([]);

    // Cache for make/model data to avoid re-fetching too often if needed, 
    // but following original logic: cache entire year data
    const [currentYearData, setCurrentYearData] = useState(null);

    const [results, setResults] = useState(null);

    // Initial data load
    useEffect(() => {
        const init = async () => {
            await loadInitialData();

            // Check for URL parameters
            const params = new URLSearchParams(location.search);
            const year = params.get('year');
            const make = params.get('make');
            const model = params.get('model');

            if (year) {
                // If year is provided, we need to load form data for that year
                setFormData(prev => ({ ...prev, year: year, make: make || '', model: model || '' }));
                try {
                    const data = await api.getPartsFormData(year);
                    setCurrentYearData(data);
                    setMakes(data.makes || []);

                    if (make && data.models_by_make && data.models_by_make[make]) {
                        setModels(data.models_by_make[make]);
                    }
                } catch (err) {
                    console.error("Error loading pre-filled data", err);
                }
            }
        };
        init();
    }, [location]);

    const loadInitialData = async () => {
        try {
            const [yearsData, categoriesData] = await Promise.all([
                api.getPartsYears(),
                api.getPartsCategories()
            ]);

            setYears(yearsData.years || []);
            setCategories(categoriesData.categories || []);
        } catch (err) {
            console.error("Error loading initial data", err);
            // Fallback for safety
            setYears([2020, 2021, 2022, 2023, 2024, 2025]);
            setCategories(["Engine", "Transmission", "Body", "Interior", "Electrical"]);
        }
    };

    const handleYearChange = async (e) => {
        const year = e.target.value;
        setFormData(prev => ({ ...prev, year, make: '', model: '', category: '', subcategory: '' }));
        setMakes([]);
        setModels([]);
        setSubcategories([]);

        if (year) {
            try {
                const data = await api.getPartsFormData(year);
                setCurrentYearData(data);
                setMakes(data.makes || []);
            } catch (err) {
                console.error(err);
                setError("Failed to load makes for selected year.");
            }
        }
    };

    const handleMakeChange = (e) => {
        const make = e.target.value;
        setFormData(prev => ({ ...prev, make, model: '', category: '', subcategory: '' }));
        setSubcategories([]);

        if (currentYearData && currentYearData.models_by_make && currentYearData.models_by_make[make]) {
            setModels(currentYearData.models_by_make[make]);
        }
    };

    const handleCategoryChange = (e) => {
        const category = e.target.value;
        setFormData(prev => ({ ...prev, category, subcategory: '' }));

        if (currentYearData && currentYearData.subcategories_by_category && currentYearData.subcategories_by_category[category]) {
            setSubcategories(currentYearData.subcategories_by_category[category]);
        } else if (currentYearData && currentYearData.all_subcategories && currentYearData.all_subcategories[category]) {
            setSubcategories(currentYearData.all_subcategories[category]);
        }
    };

    const handleSubmit = async (e) => {
        if (e) e.preventDefault();
        setLoading(true);
        setResults(null);
        setError('');

        try {
            const data = await api.searchParts(formData);
            setResults(data);
            if (data.results && data.results.length === 0) {
                setError("No parts matching your criteria were found.");
            }
        } catch (err) {
            setError(err.message || "An error occurred while searching for parts.");
        } finally {
            setLoading(false);
        }
    };

    return (
        <DashboardLayout>
            {/* Loader Overlay */}
            {loading && (
                <div className="loader-overlay z-50 fixed inset-0 flex items-center justify-center bg-black/60 backdrop-blur-sm">
                    <div className="text-center text-white">
                        <div className="spinner mb-4"></div>
                        <p className="text-2xl font-bold tracking-wider mb-2">RUNNING AUTOMATION</p>
                        <p className="text-blue-100">Searching for parts across platforms...</p>
                    </div>
                </div>
            )}

            <div className="max-w-6xl mx-auto">
                {/* Page Header */}
                <div className="text-center mb-8">
                    <div className="inline-block relative">
                        <h1 className="text-3xl font-extrabold text-gray-900 mb-2 drop-shadow-sm flex items-center justify-center tracking-tight font-display">
                            <i className="fas fa-tools mr-3 text-secondary-500 text-2xl"></i>Auto Parts Search
                        </h1>
                        <div className="h-0.5 bg-gradient-to-r from-transparent via-secondary-500/50 to-transparent rounded-full"></div>
                    </div>
                    <p className="text-gray-500 text-sm mt-3 font-medium">Find the perfect part for your vehicle with ease</p>
                </div>

                {/* Search Form */}
                <div className="bg-white/80 backdrop-blur-md rounded-2xl shadow-sm overflow-hidden border border-gray-200/50">
                    <div className="bg-white/50 px-6 py-4 border-b border-gray-100 flex items-center justify-between relative overflow-hidden">
                        <div className="absolute top-0 left-0 w-1 h-full bg-primary-500"></div>
                        <div className="relative z-10">
                            <h2 className="text-lg font-extrabold text-gray-900 flex items-center tracking-tight font-display">
                                <i className="fas fa-search-plus mr-2.5 text-primary-500 text-base"></i>Search Parameters
                            </h2>
                            <p className="text-gray-400 text-[11px] mt-0.5 font-medium uppercase tracking-wider">Specify vehicle and part requirements</p>
                        </div>
                        <div className="hidden md:flex items-center gap-2">
                            <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>
                            <span className="text-[10px] font-bold text-gray-400 uppercase tracking-widest">Real-time Scanning Active</span>
                        </div>
                    </div>

                    <form onSubmit={handleSubmit} className="p-6 bg-white">
                        {/* Vehicle Info */}
                        <div className="mb-6">
                            <h3 className="text-base font-bold text-gray-800 mb-4 flex items-center tracking-tight font-display">
                                <div className="w-7 h-7 bg-primary-50 rounded-lg flex items-center justify-center mr-3 text-primary-600 border border-primary-100/50">
                                    <i className="fas fa-car text-xs"></i>
                                </div>
                                Vehicle Information
                            </h3>
                            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                                {/* Year */}
                                <div>
                                    <label className="block text-sm font-semibold text-gray-700 mb-2">
                                        Year <span className="text-red-500">*</span>
                                    </label>
                                    <div className="relative">
                                        <i className="fas fa-calendar-alt text-primary-500 absolute left-4 top-3.5 text-xs pointer-events-none opacity-60"></i>
                                        <select
                                            value={formData.year}
                                            onChange={handleYearChange}
                                            required
                                            className="dropdown-arrow w-full pl-10 pr-10 py-2.5 border border-gray-200 rounded-xl focus:ring-2 focus:ring-primary-500/10 focus:border-primary-400 transition-all hover:border-primary-200 bg-gray-50/50 text-sm font-medium"
                                        >
                                            <option value="">Select Year</option>
                                            {years.map(y => <option key={y} value={y}>{y}</option>)}
                                        </select>
                                    </div>
                                </div>

                                {/* Make */}
                                <div>
                                    <label className="block text-sm font-semibold text-gray-700 mb-2">
                                        Make <span className="text-red-500">*</span>
                                        <span className="text-xs font-normal text-gray-500 ml-1">(Select year first)</span>
                                    </label>
                                    <div className="relative">
                                        <i className="fas fa-car text-primary-500 absolute left-4 top-3.5 text-xs pointer-events-none opacity-60"></i>
                                        <select
                                            value={formData.make}
                                            onChange={handleMakeChange}
                                            required
                                            disabled={!formData.year}
                                            className={`dropdown-arrow w-full pl-10 pr-10 py-2.5 border border-gray-200 rounded-xl focus:ring-2 focus:ring-primary-500/10 focus:border-primary-400 transition-all hover:border-primary-200 text-sm font-medium ${!formData.year ? 'bg-gray-100/50 cursor-not-allowed opacity-50' : 'bg-gray-50/50'}`}
                                        >
                                            <option value="">Select Make</option>
                                            {makes.map(m => <option key={m} value={m}>{m}</option>)}
                                        </select>
                                    </div>
                                </div>

                                {/* Model */}
                                <div>
                                    <label className="block text-sm font-semibold text-gray-700 mb-2">
                                        Model <span className="text-red-500">*</span>
                                        <span className="text-xs font-normal text-gray-500 ml-1">(Select make first)</span>
                                    </label>
                                    <div className="relative">
                                        <i className="fas fa-car-side text-primary-500 absolute left-4 top-3.5 text-xs pointer-events-none opacity-60"></i>
                                        <select
                                            value={formData.model}
                                            onChange={(e) => setFormData({ ...formData, model: e.target.value })}
                                            required
                                            disabled={!formData.make}
                                            className={`dropdown-arrow w-full pl-10 pr-10 py-2.5 border border-gray-200 rounded-xl focus:ring-2 focus:ring-primary-500/10 focus:border-primary-400 transition-all hover:border-primary-200 text-sm font-medium ${!formData.make ? 'bg-gray-100/50 cursor-not-allowed opacity-50' : 'bg-gray-50/50'}`}
                                        >
                                            <option value="">Select Model</option>
                                            {models.map(m => <option key={m} value={m}>{m}</option>)}
                                        </select>
                                    </div>
                                </div>
                            </div>
                        </div>

                        {/* Parts Info */}
                        <div className="mb-6 pt-6 border-t border-gray-50">
                            <h3 className="text-[13px] font-bold text-gray-400 mb-4 flex items-center uppercase tracking-[0.15em] font-display">
                                <i className="fas fa-cog mr-2 text-secondary-500"></i>Parts Specification
                            </h3>
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                                {/* Category */}
                                <div>
                                    <label className="block text-sm font-semibold text-gray-700 mb-2">
                                        Part Category <span className="text-red-500">*</span>
                                    </label>
                                    <div className="relative">
                                        <i className="fas fa-layer-group text-secondary-500 absolute left-4 top-3.5 text-xs pointer-events-none opacity-60"></i>
                                        <select
                                            value={formData.category}
                                            onChange={handleCategoryChange}
                                            required
                                            disabled={!formData.model}
                                            className={`dropdown-arrow w-full pl-10 pr-10 py-2.5 border border-gray-200 rounded-xl focus:ring-2 focus:ring-secondary-500/10 focus:border-secondary-400 transition-all hover:border-primary-200 text-sm font-medium ${!formData.model ? 'bg-gray-100/50 cursor-not-allowed opacity-50' : 'bg-gray-50/50'}`}
                                        >
                                            <option value="">Select Category</option>
                                            {categories.map(c => <option key={c} value={c}>{c}</option>)}
                                        </select>
                                    </div>
                                </div>

                                {/* Subcategory */}
                                <div>
                                    <label className="block text-sm font-semibold text-gray-700 mb-2">
                                        Part Type <span className="text-red-500">*</span>
                                    </label>
                                    <div className="relative">
                                        <i className="fas fa-cog text-secondary-500 absolute left-4 top-3.5 text-xs pointer-events-none opacity-60"></i>
                                        <select
                                            value={formData.subcategory}
                                            onChange={(e) => setFormData({ ...formData, subcategory: e.target.value })}
                                            required
                                            disabled={!formData.category}
                                            className={`dropdown-arrow w-full pl-10 pr-10 py-2.5 border border-gray-200 rounded-xl focus:ring-2 focus:ring-secondary-500/10 focus:border-secondary-400 transition-all hover:border-primary-200 text-sm font-medium ${!formData.category ? 'bg-gray-100/50 cursor-not-allowed opacity-50' : 'bg-gray-50/50'}`}
                                        >
                                            <option value="">Select Part Type</option>
                                            {subcategories.map(s => <option key={s} value={s}>{s}</option>)}
                                        </select>
                                    </div>
                                </div>
                            </div>
                        </div>

                        {/* Location */}
                        <div className="mb-6">
                            <h3 className="text-base font-bold text-gray-800 mb-4 flex items-center tracking-tight font-display">
                                <div className="w-7 h-7 bg-green-50 rounded-lg flex items-center justify-center mr-3 text-green-600 border border-green-100/50">
                                    <i className="fas fa-map-marker-alt text-xs"></i>
                                </div>
                                Location (Optional)
                            </h3>
                            <div className="max-w-md">
                                <label className="block text-sm font-semibold text-gray-700 mb-2">Postal Code</label>
                                <div className="relative">
                                    <i className="fas fa-map-pin text-green-500 absolute left-4 top-3.5 text-xs pointer-events-none opacity-60"></i>
                                    <input
                                        type="text"
                                        placeholder="Enter your postal code"
                                        value={formData.postal_code}
                                        onChange={(e) => setFormData({ ...formData, postal_code: e.target.value })}
                                        className="w-full pl-10 pr-4 py-2.5 border border-gray-200 rounded-xl focus:ring-2 focus:ring-green-500/10 focus:border-green-400 transition-all hover:border-green-200 text-sm font-medium bg-gray-50/50"
                                    />
                                </div>
                            </div>
                        </div>

                        {/* Error */}
                        {error && (
                            <div className="bg-red-50 border-l-4 border-red-500 text-red-700 px-6 py-4 rounded-lg mb-6 animate-shake">
                                <div className="flex items-center">
                                    <i className="fas fa-exclamation-circle text-2xl mr-3"></i>
                                    <span className="font-medium">{error}</span>
                                </div>
                            </div>
                        )}

                        {/* Submit */}
                        <div className="flex justify-center pt-4 mt-6 border-t border-gray-50">
                            <button
                                type="submit"
                                disabled={loading}
                                className="group relative px-12 py-3.5 bg-gray-900 text-white font-bold text-sm rounded-xl hover:bg-black transform hover:scale-[1.02] active:scale-95 shadow-xl transition-all duration-300 overflow-hidden disabled:opacity-50 disabled:cursor-not-allowed"
                            >
                                <span className="relative z-10 flex items-center uppercase tracking-widest">
                                    <i className="fas fa-bolt mr-2.5 text-secondary-400 group-hover:animate-pulse"></i>
                                    <span>{loading ? "Initializing..." : "Execute Search"}</span>
                                </span>
                                <div className="absolute inset-0 bg-gradient-to-r from-primary-600/20 to-secondary-500/20 opacity-0 group-hover:opacity-100 transition-opacity duration-500"></div>
                            </button>
                        </div>
                    </form>
                </div>

                {/* Results */}
                {results && (
                    <div className="mt-10 animate-fade-in-up">
                        <div className="bg-slate-50/10 backdrop-blur-md rounded-2xl shadow-sm overflow-hidden border border-gray-200/50">
                            <div className="bg-white/50 px-6 py-4 border-b border-gray-100 flex justify-between items-center relative overflow-hidden">
                                <div className="absolute top-0 left-0 w-1 h-full bg-secondary-500"></div>
                                <h2 className="text-lg font-extrabold text-gray-900 flex items-center tracking-tight font-display">
                                    <i className="fas fa-layer-group mr-2.5 text-secondary-500 text-base"></i>Found Inventory
                                </h2>
                                <span className="bg-secondary-50 text-secondary-600 px-3 py-1 rounded-full text-[10px] font-bold uppercase tracking-widest border border-secondary-100">
                                    {results.results?.length || 0} Assets
                                </span>
                            </div>
                            <div className="p-6 bg-white/40">
                                <div className="glass-card bg-slate-100/30 p-4 rounded-xl mb-6 flex flex-wrap gap-6 items-center border border-gray-200/30">
                                    <div className="hidden md:flex w-9 h-9 bg-white/60 rounded-lg items-center justify-center text-primary-400 shadow-sm border border-gray-100/50">
                                        <i className="fas fa-hashtag text-[13px]"></i>
                                    </div>
                                    <div className="grid grid-cols-2 md:grid-cols-5 gap-y-2 gap-x-6 text-[11px] flex-1">
                                        <div>
                                            <p className="text-[10px] font-black text-gray-400 uppercase tracking-widest mb-1">Year</p>
                                            <p className="font-bold text-dark-900">{formData.year}</p>
                                        </div>
                                        <div>
                                            <p className="text-[10px] font-black text-gray-400 uppercase tracking-widest mb-1">Make</p>
                                            <p className="font-bold text-dark-900">{formData.make}</p>
                                        </div>
                                        <div>
                                            <p className="text-[10px] font-black text-gray-400 uppercase tracking-widest mb-1">Model</p>
                                            <p className="font-bold text-dark-900">{formData.model}</p>
                                        </div>
                                        <div>
                                            <p className="text-[10px] font-black text-gray-400 uppercase tracking-widest mb-1">Category</p>
                                            <p className="font-bold text-dark-900">{formData.category}</p>
                                        </div>
                                        <div>
                                            <p className="text-[10px] font-black text-gray-400 uppercase tracking-widest mb-1">Part Type</p>
                                            <p className="font-bold text-dark-900">{formData.subcategory}</p>
                                        </div>
                                    </div>
                                </div>

                                {results.results && results.results.length > 0 ? (
                                    <div className="overflow-x-auto rounded-2xl border border-gray-100 shadow-inner bg-gray-50/30">
                                        <table className="w-full text-left border-collapse">
                                            <thead>
                                                <tr className="bg-gray-100/80">
                                                    <th className="px-6 py-4 text-[10px] font-black text-gray-500 uppercase tracking-widest">Part Name</th>
                                                    <th className="px-6 py-4 text-[10px] font-black text-gray-500 uppercase tracking-widest">Region</th>
                                                    <th className="px-6 py-4 text-[10px] font-black text-gray-500 uppercase tracking-widest">Valuation</th>
                                                    <th className="px-6 py-4 text-[10px] font-black text-gray-500 uppercase tracking-widest">State</th>
                                                    <th className="px-6 py-4 text-[10px] font-black text-gray-500 uppercase tracking-widest">Intelligence</th>
                                                </tr>
                                            </thead>
                                            <tbody className="divide-y divide-gray-50">
                                                {results.results.map((res, idx) => (
                                                    <tr key={idx} className="hover:bg-gray-50/30 transition-colors group">
                                                        <td className="px-6 py-3">
                                                            <div className="flex items-center">
                                                                <div className="w-6 h-6 rounded-md bg-white border border-gray-100 text-gray-400 flex items-center justify-center mr-3 group-hover:border-primary-200 group-hover:text-primary-500 transition-all">
                                                                    <i className="fas fa-cube text-[9px]"></i>
                                                                </div>
                                                                <span className="font-bold text-gray-800 text-[13px] tracking-tight">{res.part_name}</span>
                                                            </div>
                                                        </td>
                                                        <td className="px-6 py-3">
                                                            <span className="text-[11px] font-semibold text-gray-500 bg-gray-50 px-2 py-0.5 rounded border border-gray-100">
                                                                {res.location}
                                                            </span>
                                                        </td>
                                                        <td className="px-6 py-3">
                                                            <span className="font-black text-gray-900 text-[13px] tracking-tighter">{res.price}</span>
                                                        </td>
                                                        <td className="px-6 py-3">
                                                            <span className={`px-2 py-0.5 rounded text-[9px] font-bold uppercase tracking-wider border ${res.condition?.toLowerCase().includes('excellent') ? 'bg-emerald-50 text-emerald-600 border-emerald-100' :
                                                                res.condition?.toLowerCase().includes('good') ? 'bg-indigo-50 text-indigo-600 border-indigo-100' :
                                                                    'bg-gray-50 text-gray-500 border-gray-100'
                                                                }`}>
                                                                {res.condition}
                                                            </span>
                                                        </td>
                                                        <td className="px-6 py-3">
                                                            <p className="text-[11px] text-gray-400 font-medium leading-relaxed max-w-xs truncate" title={res.details}>
                                                                {res.details}
                                                            </p>
                                                        </td>
                                                    </tr>
                                                ))}
                                            </tbody>
                                        </table>
                                    </div>
                                ) : (
                                    <div className="bg-yellow-50 border border-yellow-100 p-8 rounded-[2rem] text-center">
                                        <div className="w-16 h-16 bg-white rounded-full flex items-center justify-center mx-auto mb-4 text-yellow-500 shadow-soft">
                                            <i className="fas fa-info-circle text-2xl"></i>
                                        </div>
                                        <h4 className="text-lg font-bold text-yellow-800 mb-1">Search Notification</h4>
                                        <p className="text-yellow-700 font-medium">
                                            {results.message || "No results were returned from the automated scanning protocol."}
                                        </p>
                                    </div>
                                )}
                            </div>
                        </div>
                    </div>
                )}
            </div>
            <Footer />
        </DashboardLayout>
    );
};

export default PartsSearch;
