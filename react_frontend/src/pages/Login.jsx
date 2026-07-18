import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../services/api';
import logo from '../assets/autoshoplogo.png';
import Footer from '../components/Footer';

const Login = () => {
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [error, setError] = useState('');
    const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

    const handleLogin = async (e) => {
        e.preventDefault();
        setError('');

        try {
            const data = await api.login(email, password);
            if (data.role === "admin") {
                window.location.href = "/admin_dashboard";
            } else {
                window.location.href = "/dashboard";
            }
        } catch (err) {
            setError(err.message || "Invalid credentials");
        }
    };

    return (
        <div className="flex flex-col min-h-screen bg-gradient-to-br from-blue-900 to-blue-500 font-sans">
            {/* Landing Page Style Header */}
            <header id="navbar" className="bg-white shadow-soft fixed w-full z-40 transition-all duration-300">
                <div className="max-w-[1600px] mx-auto flex justify-between items-center px-6 md:px-12 py-4">
                    <div className="h-16 sm:h-16 flex items-center">
                        <Link to="/">
                            <img src={logo} alt="BuySellOS" className="h-18 w-auto object-contain" />
                        </Link>
                    </div>
                    <nav className="hidden lg:flex space-x-4 xl:space-x-8 text-sm font-medium items-center justify-end">
                        <a href="/#features" className="hover:text-primary-600 transition-colors">Features</a>
                        <a href="/#automation" className="hover:text-primary-600 transition-colors">Automation</a>
                        <a href="/#testimonials" className="hover:text-primary-600 transition-colors">Testimonials</a>
                        <a href="/#faq" className="hover:text-primary-600 transition-colors">FAQ</a>
                        <Link to="/buysell" className="lg:ml-6 xl:ml-12 px-6 xl:px-8 py-3.5 rounded-[1.25rem] bg-gradient-to-br from-red-400 via-secondary-500 to-red-600 text-white font-black text-sm shadow-[0_15px_35px_-5px_rgba(239,68,68,0.4)] hover:shadow-[0_20px_45px_-5px_rgba(239,68,68,0.5)] hover:-translate-y-1 transition-all duration-300 ring-2 ring-white/20 uppercase tracking-wider">
                            Buy / Sell
                        </Link>
                    </nav>
                    <button onClick={() => setMobileMenuOpen(!mobileMenuOpen)} className="lg:hidden text-gray-800 focus:outline-none">
                        <i className={`fas ${mobileMenuOpen ? 'fa-times' : 'fa-bars'} text-xl`}></i>
                    </button>
                </div>

                {/* Mobile Menu */}
                {mobileMenuOpen && (
                    <div className="lg:hidden bg-white px-6 py-4 shadow-medium border-t">
                        <div className="flex flex-col space-y-4">
                            <a href="/#features" className="hover:text-primary-600 transition-colors" onClick={() => setMobileMenuOpen(false)}>Features</a>
                            <a href="/#automation" className="hover:text-primary-600 transition-colors" onClick={() => setMobileMenuOpen(false)}>Automation</a>
                            <a href="/#testimonials" className="hover:text-primary-600 transition-colors" onClick={() => setMobileMenuOpen(false)}>Testimonials</a>
                            <a href="/#faq" className="hover:text-primary-600 transition-colors" onClick={() => setMobileMenuOpen(false)}>FAQ</a>
                            <div className="flex flex-col space-y-2 pt-2">
                                <Link to="/buysell" className="w-full text-center py-4 rounded-2xl bg-gradient-to-br from-red-400 via-secondary-500 to-red-600 text-white font-black shadow-xl shadow-red-100/50 flex items-center justify-center gap-2" onClick={() => setMobileMenuOpen(false)}>
                                    <i className="fas fa-shopping-cart text-xs"></i> Buy / Sell
                                </Link>
                            </div>
                        </div>
                    </div>
                )}
            </header>

            <div className="flex-grow flex items-center justify-center p-4 pt-32">
                <div className="bg-white shadow-2xl rounded-2xl max-w-md w-full p-6 sm:p-8 text-center">
                    <div className="mb-4 sm:mb-6">
                        <img src={logo} alt="BuySellOS" className="h-12 mx-auto mb-4 object-contain" />
                        <h1 className="text-2xl sm:text-3xl font-extrabold text-gray-900">Welcome Back</h1>
                        <p className="text-gray-600 text-sm mt-1 uppercase tracking-widest font-bold">Admin Portal</p>
                    </div>

                    <form onSubmit={handleLogin} className="space-y-5">
                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-1">Email Address</label>
                            <input
                                type="email"
                                value={email}
                                onChange={(e) => setEmail(e.target.value)}
                                placeholder="admin@example.com"
                                className="w-full border border-gray-300 rounded-lg px-4 py-2 focus:ring-2 focus:ring-blue-500 focus:outline-none"
                                required
                            />
                        </div>

                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-1">Password</label>
                            <input
                                type="password"
                                value={password}
                                onChange={(e) => setPassword(e.target.value)}
                                placeholder="••••••••"
                                className="w-full border border-gray-300 rounded-lg px-4 py-2 focus:ring-2 focus:ring-blue-500 focus:outline-none"
                                required
                            />
                        </div>

                        {error && <p className="text-red-500 text-sm">{error}</p>}

                        <button type="submit" className="w-full bg-gradient-to-r from-red-500 to-secondary-600 hover:from-red-600 hover:to-secondary-700 text-white font-semibold py-2.5 rounded-lg shadow-lg hover:shadow-xl transition-all transform hover:-translate-y-0.5">
                            Login
                        </button>
                    </form>

                    <div className="text-center mt-6">
                        <a href="/" className="text-sm text-blue-700 hover:underline">← Back to Home</a>
                    </div>

                    <p className="text-center text-gray-500 text-xs mt-6">
                        © <span className="text-red-600 font-black">BuySellOS</span>
                    </p>
                </div>
            </div>
            <Footer />
        </div>
    );
};

export default Login;
