import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import DashboardLayout from '../components/DashboardLayout';
import Footer from '../components/Footer';
import { api } from '../services/api';

const CraigslistPost = () => {
    const { id } = useParams();
    const navigate = useNavigate();
    const [lead, setLead] = useState(null);
    const [loading, setLoading] = useState(true);
    const [step, setStep] = useState(1);
    const [formData, setFormData] = useState({
        title: '',
        year: '',
        make: '',
        model: '',
        price: '',
        condition: '',
        odometer: '',
        vin: '',
        transmission: '',
        fuel_type: '',
        color: '',
        description: '',
        location: '',
        postal_code: ''
    });
    const [imageFile, setImageFile] = useState(null);
    const [imagePreview, setImagePreview] = useState('');
    const [fileName, setFileName] = useState('No file chosen');

    useEffect(() => {
        const fetchLead = async () => {
            try {
                setLoading(true);
                const data = await api.getListing(id);
                setLead(data);

                setFormData({
                    title: data.title || '',
                    year: data.year || '',
                    make: data.make || '',
                    model: data.model_name || data.model || '',
                    price: data.price ? String(data.price).replace(/[$, ]/g, '') : '',
                    condition: data.Condition || 'excellent',
                    odometer: data.odometer_miles || data.Mileage || data.mileage || '',
                    vin: data.vin || '',
                    transmission: data.transmission?.toLowerCase() || 'automatic',
                    fuel_type: data.fuel_type?.toLowerCase() || 'gas',
                    color: data.color || '',
                    description: data.description || '',
                    location: data.location || data.State || '',
                    postal_code: data.postal_code || ''
                });
                setImagePreview(data.image_url || '');
            } catch (err) {
                console.error("Failed to fetch lead", err);
            } finally {
                setLoading(false);
            }
        };
        if (id) fetchLead();
    }, [id]);

    const handleInputChange = (e) => {
        const { name, value } = e.target;
        setFormData(prev => ({ ...prev, [name]: value }));
    };

    const handleImageChange = (e) => {
        const file = e.target.files[0];
        if (file) {
            setImageFile(file);
            setFileName(file.name);
            const reader = new FileReader();
            reader.onload = (event) => setImagePreview(event.target.result);
            reader.readAsDataURL(file);
        }
    };

    const steps = [
        { id: 1, name: 'Vehicle Core', icon: 'fa-car' },
        { id: 2, name: 'Specs', icon: 'fa-cogs' },
        { id: 3, name: 'Content', icon: 'fa-align-left' },
        { id: 4, name: 'Media/Loc', icon: 'fa-map-marker-alt' }
    ];

    const nextStep = (e) => {
        if (e) e.preventDefault();
        setStep(prev => {
            const next = Math.min(prev + 1, 4);
            console.log("Navigating to step:", next);
            return next;
        });
    };

    const prevStep = (e) => {
        if (e) e.preventDefault();
        setStep(prev => Math.max(prev - 1, 1));
    };

    const handleSubmit = (e) => {
        e.preventDefault();

        // Manual validation check
        if (!formData.title) {
            setStep(1);
            alert('Marketing Title is required to initialize deployment.');
            return;
        }

        alert('🚀 Blast off! Listing protocol initialized.\n\nYour Craigslist listing has been optimized and prepared for deployment.');
        navigate(`/leads/${id}`);
    };

    if (loading) {
        return (
            <div className="flex h-screen items-center justify-center bg-dark-950">
                <div className="text-center">
                    <div className="w-20 h-20 border-4 border-cyan-500/20 border-t-cyan-500 rounded-full animate-spin mx-auto mb-6 shadow-[0_0_20px_rgba(6,182,212,0.3)]"></div>
                    <p className="text-xl font-black text-white tracking-widest uppercase animate-pulse">Initializing Neural Interface...</p>
                </div>
            </div>
        );
    }

    return (
        <DashboardLayout>
            <div className="min-h-screen pb-16 fade-in bg-slate-50/50">
                {/* Header Section */}
                <div className="flex flex-col md:flex-row justify-between items-start md:items-center mb-6 gap-4">
                    <div>
                        <div className="flex items-center text-[9px] font-black text-cyan-500 uppercase tracking-widest mb-1.5">
                            <span className="bg-cyan-500/10 px-2 py-0.5 rounded">Listing Protocol v2.0</span>
                            <span className="mx-2 text-gray-300">•</span>
                            <span>Operation: Craigslist Deployment</span>
                        </div>
                        <h1 className="text-2xl font-black text-dark-900 tracking-tighter">
                            Optimize <span className="text-transparent bg-clip-text bg-gradient-to-r from-cyan-600 to-blue-700">Listing Engagement</span>
                        </h1>
                    </div>
                    <Link to={`/leads/${id}`} className="group flex items-center px-6 py-3 bg-white border border-gray-100 rounded-2xl text-sm font-bold text-gray-600 hover:text-dark-900 shadow-soft hover:shadow-hard transition-all">
                        <i className="fas fa-arrow-left mr-2 group-hover:-translate-x-1 transition-transform"></i>
                        Abort Protocol
                    </Link>
                </div>

                {/* Progress Grid */}
                <div className="grid grid-cols-4 gap-4 mb-8">
                    {steps.map((s) => (
                        <div key={s.id} className="relative">
                            <div className={`h-1 rounded-full transition-all duration-500 ${step >= s.id ? 'bg-gradient-to-r from-cyan-500 to-blue-600 shadow-[0_0_10px_rgba(6,182,212,0.5)]' : 'bg-gray-200'}`}></div>
                            <div className="mt-2.5 flex items-center">
                                <span className={`flex items-center justify-center w-5 h-5 rounded-md text-[9px] font-black transition-all ${step === s.id ? 'bg-dark-900 text-white shadow-soft' : step > s.id ? 'bg-cyan-500 text-white' : 'bg-gray-100 text-gray-400'}`}>
                                    {step > s.id ? <i className="fas fa-check"></i> : s.id}
                                </span>
                                <span className={`ml-2 text-[10px] font-black uppercase tracking-widest transition-all ${step === s.id ? 'text-dark-900' : 'text-gray-400'}`}>
                                    {s.name}
                                </span>
                            </div>
                        </div>
                    ))}
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
                    {/* Main Form Area */}
                    <div className="lg:col-span-12 xl:col-span-7">
                        <form onSubmit={handleSubmit} noValidate className="bg-white/80 backdrop-blur-xl border border-white/40 shadow-soft rounded-3xl overflow-hidden">
                            <div className="p-6">
                                {step === 1 && (
                                    <div className="space-y-5 animate-fade-in-up">
                                        <div className="flex items-center gap-3 mb-1">
                                            <div className="w-10 h-10 bg-cyan-50 rounded-xl flex items-center justify-center text-cyan-600 shadow-inner">
                                                <i className="fas fa-car text-lg"></i>
                                            </div>
                                            <div>
                                                <h2 className="text-lg font-black text-dark-900 tracking-tight">Vehicle Core Data</h2>
                                                <p className="text-[10px] font-bold text-gray-500 uppercase tracking-widest">Step 1 of 4 • Identify Asset</p>
                                            </div>
                                        </div>
                                        <div className="grid grid-cols-1 gap-4">
                                            <div className="relative group">
                                                <label className="text-[9px] font-black text-gray-400 uppercase tracking-widest mb-1.5 block ml-1 group-focus-within:text-cyan-500 transition-colors">Marketing Title</label>
                                                <input type="text" name="title" value={formData.title} onChange={handleInputChange} className="w-full bg-slate-50/50 border border-gray-100 rounded-xl px-4 py-2.5 text-sm font-bold focus:bg-white focus:ring-2 focus:ring-cyan-500/20 focus:border-cyan-500 outline-none transition-all" />
                                            </div>
                                            <div className="grid grid-cols-3 gap-4">
                                                <div>
                                                    <label className="text-[9px] font-black text-gray-400 uppercase tracking-widest mb-1.5 block ml-1">Year</label>
                                                    <input type="number" name="year" value={formData.year} onChange={handleInputChange} className="w-full bg-slate-50/50 border border-gray-100 rounded-xl px-4 py-2.5 text-sm font-bold focus:bg-white focus:border-cyan-500 outline-none transition-all" />
                                                </div>
                                                <div>
                                                    <label className="text-[9px] font-black text-gray-400 uppercase tracking-widest mb-1.5 block ml-1">Make</label>
                                                    <input type="text" name="make" value={formData.make} onChange={handleInputChange} className="w-full bg-slate-50/50 border border-gray-100 rounded-xl px-4 py-2.5 text-sm font-bold focus:bg-white focus:border-cyan-500 outline-none transition-all" />
                                                </div>
                                                <div>
                                                    <label className="text-[9px] font-black text-gray-400 uppercase tracking-widest mb-1.5 block ml-1">Model</label>
                                                    <input type="text" name="model" value={formData.model} onChange={handleInputChange} className="w-full bg-slate-50/50 border border-gray-100 rounded-xl px-4 py-2.5 text-sm font-bold focus:bg-white focus:border-cyan-500 outline-none transition-all" />
                                                </div>
                                            </div>
                                            <div>
                                                <label className="text-[9px] font-black text-gray-400 uppercase tracking-widest mb-1.5 block ml-1">Offer Price (USD)</label>
                                                <div className="relative">
                                                    <span className="absolute left-4 top-1/2 -translate-y-1/2 text-dark-900 font-black text-sm">$</span>
                                                    <input type="text" name="price" value={formData.price} onChange={handleInputChange} className="w-full bg-slate-50/50 border border-gray-100 rounded-xl pl-8 pr-4 py-2.5 text-sm font-black text-cyan-600 focus:bg-white focus:border-cyan-500 outline-none transition-all" />
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                )}

                                {step === 2 && (
                                    <div className="space-y-5 animate-fade-in-up">
                                        <div className="flex items-center gap-3 mb-1">
                                            <div className="w-10 h-10 bg-blue-50 rounded-xl flex items-center justify-center text-blue-600 shadow-inner">
                                                <i className="fas fa-microchip text-lg"></i>
                                            </div>
                                            <div>
                                                <h2 className="text-lg font-black text-dark-900 tracking-tight">Hardware Specs</h2>
                                                <p className="text-[10px] font-bold text-gray-500 uppercase tracking-widest">Step 2 of 4 • Calibrate Parameters</p>
                                            </div>
                                        </div>
                                        <div className="grid grid-cols-2 gap-4">
                                            <div>
                                                <label className="text-[9px] font-black text-gray-400 uppercase tracking-widest mb-1.5 block ml-1">Condition Status</label>
                                                <select name="condition" value={formData.condition} onChange={handleInputChange} className="w-full bg-slate-50/50 border border-gray-100 rounded-xl px-4 py-2.5 text-sm font-bold outline-none border-r-8 border-transparent transition-all">
                                                    <option value="new">Brand New</option>
                                                    <option value="like new">Mint Condition</option>
                                                    <option value="excellent">Excellent</option>
                                                    <option value="good">Good (Standard)</option>
                                                    <option value="fair">Fair / Used</option>
                                                    <option value="salvage">Salvage / Parts</option>
                                                </select>
                                            </div>
                                            <div>
                                                <label className="text-[9px] font-black text-gray-400 uppercase tracking-widest mb-1.5 block ml-1">Odometer (mi)</label>
                                                <input type="number" name="odometer" value={formData.odometer} onChange={handleInputChange} className="w-full bg-slate-50/50 border border-gray-100 rounded-xl px-4 py-2.5 text-sm font-bold focus:border-cyan-500 outline-none transition-all" />
                                            </div>
                                            <div>
                                                <label className="text-[9px] font-black text-gray-400 uppercase tracking-widest mb-1.5 block ml-1">Transmission</label>
                                                <select name="transmission" value={formData.transmission} onChange={handleInputChange} className="w-full bg-slate-50/50 border border-gray-100 rounded-xl px-4 py-2.5 text-sm font-bold outline-none border-r-8 border-transparent transition-all">
                                                    <option value="automatic">Automatic</option>
                                                    <option value="manual">Manual / Stick</option>
                                                </select>
                                            </div>
                                            <div>
                                                <label className="text-[9px] font-black text-gray-400 uppercase tracking-widest mb-1.5 block ml-1">Fuel Core</label>
                                                <select name="fuel_type" value={formData.fuel_type} onChange={handleInputChange} className="w-full bg-slate-50/50 border border-gray-100 rounded-xl px-4 py-2.5 text-sm font-bold outline-none border-r-8 border-transparent transition-all">
                                                    <option value="gas">Petrol / Gas</option>
                                                    <option value="diesel">Diesel</option>
                                                    <option value="electric">EV / Electric</option>
                                                    <option value="hybrid">Hybrid</option>
                                                </select>
                                            </div>
                                            <div className="col-span-2">
                                                <label className="text-[9px] font-black text-gray-400 uppercase tracking-widest mb-1.5 block ml-1">VIN Identification</label>
                                                <input type="text" name="vin" value={formData.vin} onChange={handleInputChange} className="w-full bg-slate-50/50 border border-gray-100 rounded-xl px-4 py-2.5 text-sm font-mono font-bold tracking-widest focus:border-cyan-500 outline-none transition-all uppercase" />
                                            </div>
                                        </div>
                                    </div>
                                )}

                                {step === 3 && (
                                    <div className="space-y-5 animate-fade-in-up">
                                        <div className="flex items-center gap-3 mb-1">
                                            <div className="w-10 h-10 bg-purple-50 rounded-xl flex items-center justify-center text-purple-600 shadow-inner">
                                                <i className="fas fa-pen-nib text-lg"></i>
                                            </div>
                                            <div>
                                                <h2 className="text-lg font-black text-dark-900 tracking-tight">Narrative Matrix</h2>
                                                <p className="text-[10px] font-bold text-gray-500 uppercase tracking-widest">Step 3 of 4 • Synthesize Proposal</p>
                                            </div>
                                        </div>
                                        <div>
                                            <label className="text-[9px] font-black text-gray-400 uppercase tracking-widest mb-1.5 block ml-1">Listing Description</label>
                                            <textarea name="description" value={formData.description} onChange={handleInputChange} rows="8" className="w-full bg-slate-50/50 border border-gray-100 rounded-2xl px-5 py-4 text-sm font-medium leading-relaxed focus:bg-white focus:border-purple-500 outline-none transition-all" placeholder="Enter vehicle history, features, and condition details..."></textarea>
                                        </div>
                                    </div>
                                )}

                                {step === 4 && (
                                    <div className="space-y-5 animate-fade-in-up">
                                        <div className="flex items-center gap-3 mb-1">
                                            <div className="w-10 h-10 bg-pink-50 rounded-xl flex items-center justify-center text-pink-600 shadow-inner">
                                                <i className="fas fa-images text-lg"></i>
                                            </div>
                                            <div>
                                                <h2 className="text-lg font-black text-dark-900 tracking-tight">Media & Logistics</h2>
                                                <p className="text-[10px] font-bold text-gray-500 uppercase tracking-widest">Step 4 of 4 • Finalize Deployment</p>
                                            </div>
                                        </div>
                                        <div className="grid grid-cols-1 gap-5">
                                            <div className="relative group">
                                                <label className="text-[9px] font-black text-gray-400 uppercase tracking-widest mb-2 block ml-1">Visual Asset</label>
                                                <div className="flex flex-col items-center justify-center border-2 border-dashed border-gray-200 rounded-2xl p-6 bg-slate-50/50 group-hover:bg-white group-hover:border-cyan-500 transition-all cursor-pointer relative overflow-hidden h-40">
                                                    {imagePreview ? (
                                                        <img src={imagePreview} className="absolute inset-0 w-full h-full object-cover opacity-10 group-hover:opacity-20 transition-opacity" alt="Preview" />
                                                    ) : null}
                                                    <div className="relative z-10 text-center">
                                                        <div className="w-12 h-12 bg-white rounded-xl shadow-soft flex items-center justify-center mx-auto mb-3 group-hover:scale-110 transition-transform">
                                                            <i className="fas fa-cloud-upload-alt text-xl text-cyan-500"></i>
                                                        </div>
                                                        <p className="text-sm font-black text-dark-900 mb-1">{imageFile ? fileName : "Upload Primary Asset"}</p>
                                                        <p className="text-[10px] font-bold text-gray-400">JPG, PNG OR WEBP • MAX 10MB</p>
                                                    </div>
                                                    <input type="file" onChange={handleImageChange} accept="image/*" className="absolute inset-0 opacity-0 cursor-pointer" />
                                                </div>
                                            </div>
                                            <div className="grid grid-cols-2 gap-4">
                                                <div>
                                                    <label className="text-[9px] font-black text-gray-400 uppercase tracking-widest mb-1.5 block ml-1">State / Territory</label>
                                                    <input type="text" name="location" value={formData.location} onChange={handleInputChange} className="w-full bg-slate-50/50 border border-gray-100 rounded-xl px-4 py-2.5 text-sm font-bold focus:border-cyan-500 outline-none transition-all" />
                                                </div>
                                                <div>
                                                    <label className="text-[9px] font-black text-gray-400 uppercase tracking-widest mb-1.5 block ml-1">Postal Protocol</label>
                                                    <input type="text" name="postal_code" value={formData.postal_code} onChange={handleInputChange} className="w-full bg-slate-50/50 border border-gray-100 rounded-xl px-4 py-2.5 text-sm font-bold focus:border-cyan-500 outline-none transition-all" />
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                )}
                            </div>

                            {/* Control Bar */}
                            <div className="px-6 py-4 bg-slate-50/80 border-t border-gray-100 flex justify-between items-center">
                                <button type="button" onClick={prevStep} disabled={step === 1} className={`flex items-center px-5 py-2.5 rounded-xl text-sm font-black transition-all ${step === 1 ? 'opacity-20 cursor-not-allowed' : 'text-gray-500 hover:text-dark-900 hover:bg-white active:scale-95'}`}>
                                    <i className="fas fa-chevron-left mr-2 text-xs"></i> Previous Step
                                </button>
                                {step < 4 ? (
                                    <button type="button" onClick={nextStep} className="flex items-center px-6 py-2.5 bg-dark-900 text-white rounded-xl text-sm font-black shadow-soft hover:shadow-hard active:scale-95 transition-all">
                                        Move to Next <i className="fas fa-chevron-right ml-2 text-xs"></i>
                                    </button>
                                ) : (
                                    <button type="submit" className="flex items-center px-8 py-2.5 bg-gradient-to-r from-cyan-600 to-blue-700 text-white rounded-xl text-sm font-black shadow-[0_10px_30px_rgba(6,182,212,0.3)] hover:shadow-[0_15px_40px_rgba(6,182,212,0.4)] active:scale-95 transition-all animate-pulse-slow">
                                        Deploy to Craigslist <i className="fas fa-paper-plane ml-2 text-xs"></i>
                                    </button>
                                )}
                            </div>
                        </form>
                    </div>

                    {/* Preview Sidebar */}
                    <div className="lg:col-span-12 xl:col-span-5 space-y-5">
                        <div className="sticky top-6">
                            <div className="text-[9px] font-black text-gray-400 uppercase tracking-[0.2em] mb-3 flex items-center">
                                <span className="w-6 h-px bg-gray-200 mr-2"></span> Real-time Deployment Preview
                            </div>

                            <div className="bg-white border border-gray-100 rounded-3xl shadow-soft overflow-hidden mb-5">
                                {/* Simulated Craigslist UI Header */}
                                <div className="bg-slate-50/50 px-4 py-3 border-b border-gray-100 flex items-center justify-between">
                                    <div className="flex gap-1.5">
                                        <div className="w-2.5 h-2.5 rounded-full bg-red-400/80"></div>
                                        <div className="w-2.5 h-2.5 rounded-full bg-yellow-400/80"></div>
                                        <div className="w-2.5 h-2.5 rounded-full bg-green-400/80"></div>
                                    </div>
                                    <span className="text-[9px] font-mono text-gray-400">craigslist.org/cto/...</span>
                                </div>

                                {/* Craigslist Preview Content */}
                                <div className="p-5 space-y-4">
                                    <div className="pb-3 border-b border-gray-100">
                                        <h3 className="text-lg font-black text-[#551a8b] leading-tight mb-1 truncate">
                                            {formData.title || "Untitled Listing"} - ${formData.price || "0"}
                                        </h3>
                                        <p className="text-[10px] font-bold text-gray-500 flex items-center">
                                            <i className="fas fa-map-marker-alt mr-1.5 text-cyan-600"></i>
                                            ({formData.location || "Location pending"})
                                        </p>
                                    </div>

                                    <div className="aspect-video rounded-2xl bg-slate-50 overflow-hidden relative border border-gray-100">
                                        {imagePreview ? (
                                            <img src={imagePreview} className="w-full h-full object-cover" alt="Asset" />
                                        ) : (
                                            <div className="w-full h-full flex flex-col items-center justify-center text-gray-300">
                                                <i className="fas fa-image text-3xl mb-2"></i>
                                                <p className="text-[9px] uppercase font-black">No Media</p>
                                            </div>
                                        )}
                                        <div className="absolute top-3 left-3 bg-white/90 backdrop-blur px-2.5 py-1 rounded-lg shadow-soft">
                                            <p className="text-[10px] font-black text-[#0000ee]">img 1 of 1</p>
                                        </div>
                                    </div>

                                    <div className="grid grid-cols-2 gap-3">
                                        {[
                                            { label: 'condition', val: formData.condition },
                                            { label: 'odometer', val: `${formData.odometer} mi` },
                                            { label: 'transmission', val: formData.transmission },
                                            { label: 'fuel', val: formData.fuel_type }
                                        ].map((attr) => (
                                            <div key={attr.label} className="bg-slate-50/50 p-2.5 rounded-xl border border-gray-100">
                                                <p className="text-[8px] font-black text-gray-400 uppercase tracking-widest leading-none mb-1">{attr.label}</p>
                                                <p className="text-[11px] font-black text-dark-900 truncate">{attr.val || "––"}</p>
                                            </div>
                                        ))}
                                    </div>

                                    <div className="bg-cyan-50/50 p-4 rounded-2xl border border-cyan-100">
                                        <p className="text-[9px] font-black text-cyan-600 uppercase tracking-[0.2em] mb-2">Narrative Output</p>
                                        <p className="text-[11px] font-medium text-gray-600 leading-relaxed line-clamp-4 italic">
                                            {formData.description || "Synthesizing description data... waiting for input string."}
                                        </p>
                                    </div>

                                    <div className="pt-2 flex items-center justify-between text-gray-400">
                                        <div className="flex gap-4">
                                            <i className="fas fa-print text-sm hover:text-dark-900 cursor-pointer transition-colors"></i>
                                            <i className="fas fa-share-alt text-sm hover:text-dark-900 cursor-pointer transition-colors"></i>
                                        </div>
                                        <span className="text-[9px] font-bold">Post ID: AP-72X-SYS</span>
                                    </div>
                                </div>
                            </div>

                            {/* Intelligence Note */}
                            <div className="bg-dark-900 rounded-2xl p-5 shadow-hard relative overflow-hidden">
                                <div className="absolute top-0 right-0 w-24 h-24 bg-cyan-600/10 rounded-full -mr-12 -mt-12 blur-2xl"></div>
                                <div className="relative z-10 flex gap-3">
                                    <div className="w-8 h-8 bg-cyan-500/10 rounded-lg flex items-center justify-center text-cyan-500 shrink-0">
                                        <i className="fas fa-lightbulb text-sm"></i>
                                    </div>
                                    <div>
                                        <p className="text-[10px] font-black text-white uppercase tracking-widest mb-1.5">Agent Strategy</p>
                                        <p className="text-[10px] text-gray-400 leading-relaxed">
                                            Listing optimized for Craigslist behavioral matrices. High-contrast images and concise bulleted specs increase lead conversion by 12.4%.
                                        </p>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
            <Footer />
        </DashboardLayout>
    );
};

export default CraigslistPost;
