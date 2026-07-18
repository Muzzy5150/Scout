import { useNavigate, Link } from 'react-router-dom';
import logo from '../assets/autoshoplogo.png';
import Footer from '../components/Footer';

const UnderConstruction = () => {
    const navigate = useNavigate();

    const comingSoonFeatures = [
        {
            icon: "fas fa-brain-circuit",
            title: "Advanced Predictive Analytics",
            desc: "Predicting market trends and vehicle demand before they happen using deep learning models."
        },
        {
            icon: "fas fa-route",
            title: "Automated Logistics Engine",
            desc: "Smart routing and carrier matching for seamless vehicle transport across state lines."
        },
        {
            icon: "fas fa-shield-halved",
            title: "AI Fraud Detection",
            desc: "Advanced multi-layer verification system to ensure every lead and transaction is legitimate."
        },
        {
            icon: "fas fa-comments-dollar",
            title: "Dynamic Negotiation Bot",
            desc: "AI agents that can intelligently negotiate prices based on real-time market data."
        }
    ];

    return (
        <div className="font-sans text-gray-900 bg-gray-50 overflow-x-hidden min-h-screen flex flex-col">
            {/* Public Header */}
            <header id="navbar" className="bg-white shadow-soft fixed w-full z-40 transition-all duration-300 border-b border-gray-100">
                <div className="max-w-[1600px] mx-auto flex justify-between items-center px-6 md:px-12 py-4">
                    <div className="h-16 flex items-center">
                        <Link to="/">
                            <img src={logo} alt="BuySellOS" className="h-18 w-auto object-contain" />
                        </Link>
                    </div>
                    <div className="flex space-x-4">
                        <Link to="/" className="px-6 py-2.5 rounded-xl bg-primary-700 text-white font-bold hover:bg-primary-800 transition shadow-lg hover:shadow-primary-100 shadow-primary-200/50">
                            Back to Home
                        </Link>
                    </div>
                </div>
            </header>

            <main className="flex-grow pt-32 pb-20 px-6">
                <div className="max-w-7xl mx-auto">
                    {/* Hero Section */}
                    <div className="text-center mb-20">
                        <div className="relative inline-block mb-8">
                            <div className="absolute -inset-4 bg-gradient-to-r from-red-500 via-secondary-500 to-primary-600 rounded-full blur-xl opacity-20 animate-pulse"></div>
                            <div className="relative bg-white p-10 rounded-full shadow-2xl flex items-center justify-center w-32 h-32 md:w-48 md:h-48 mx-auto border border-gray-100">
                                <i className="fas fa-tools text-primary-600 text-5xl md:text-7xl animate-bounce"></i>
                            </div>
                        </div>

                        <h1 className="text-5xl md:text-7xl font-black gradient-text tracking-tight mb-6">
                            Building the Future
                        </h1>
                        <p className="text-xl md:text-2xl text-gray-600 max-w-3xl mx-auto leading-relaxed">
                            This sector is currently being engineered by our world-class AI team. We're deploying advanced neural networks to revolutionize this module.
                        </p>

                        <div className="flex flex-col sm:flex-row justify-center gap-4 mt-10">
                            <button
                                onClick={() => navigate(-1)}
                                className="px-10 py-4 bg-primary-700 text-white font-bold rounded-2xl hover:bg-primary-800 shadow-2xl shadow-primary-200/50 transition-all transform hover:-translate-y-1 flex items-center justify-center gap-2"
                            >
                                <i className="fas fa-arrow-left"></i> Go Back
                            </button>
                            <button
                                onClick={() => navigate('/')}
                                className="px-10 py-4 bg-white text-primary-700 border-2 border-primary-100 font-bold rounded-2xl hover:bg-gray-50 shadow-xl transition-all transform hover:-translate-y-1"
                            >
                                Back to Home
                            </button>
                        </div>
                    </div>

                    {/* Features Coming Soon */}
                    {/* <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8">
                        {comingSoonFeatures.map((feature, idx) => (
                            <div key={idx} className="bg-white p-8 rounded-[2rem] shadow-soft border border-gray-100 hover:shadow-xl transition-all duration-500 transform hover:-translate-y-2 group">
                                <div className="w-16 h-16 bg-primary-50 rounded-2xl flex items-center justify-center mb-6 text-primary-600 group-hover:scale-110 transition-transform duration-300">
                                    <i className={`${feature.icon} text-3xl`}></i>
                                </div>
                                <h3 className="text-xl font-bold mb-3 text-gray-900">{feature.title}</h3>
                                <p className="text-gray-600 leading-relaxed">
                                    {feature.desc}
                                </p>
                                <div className="mt-6 flex items-center gap-2 text-primary-600 font-bold text-sm">
                                    <span className="w-2 h-2 rounded-full bg-primary-600 animate-pulse"></span>
                                    DEVELOPMENT IN PROGRESS
                                </div>
                            </div>
                        ))}
                    </div> */}

                    {/* Newsletter/Stay Updated */}
                    <div className="mt-24 relative overflow-hidden rounded-[3rem] bg-primary-900 p-12 md:p-20 text-center text-white">
                        <div className="absolute top-0 left-0 w-full h-full bg-[radial-gradient(circle_at_top_right,rgba(239,68,68,0.2),transparent)]"></div>
                        <div className="relative z-10">
                            <h2 className="text-3xl md:text-5xl font-black mb-6">Want to be the first to know?</h2>
                            <p className="text-primary-100 text-lg md:text-xl mb-10 max-w-2xl mx-auto opacity-80">
                                Leave your email and we'll notify you the moment this feature goes live.
                            </p>
                            <form className="flex flex-col sm:flex-row gap-4 max-w-xl mx-auto" onSubmit={(e) => { e.preventDefault(); alert('We will notify you soon!'); }}>
                                <input
                                    type="email"
                                    placeholder="Enter your work email"
                                    className="flex-grow px-8 py-5 rounded-2xl bg-white/10 border border-white/20 text-white placeholder:text-white/40 focus:outline-none focus:ring-2 focus:ring-white/30 backdrop-blur-md"
                                    required
                                />
                                <button className="px-10 py-5 bg-white text-primary-900 font-black rounded-2xl hover:bg-primary-50 transition-all shadow-2xl">
                                    NOTIFY ME
                                </button>
                            </form>
                        </div>
                    </div>
                </div>
            </main>

            <Footer />
        </div>
    );
};

export default UnderConstruction;
