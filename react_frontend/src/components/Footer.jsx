import React from 'react';
import { Link } from 'react-router-dom';
import buySellLogo from '../assets/buyselllogo.png';

const Footer = ({ variant = 'dashboard' }) => {
    const isDashboard = variant === 'dashboard';
    const currentLogo = buySellLogo;
    const companyName = 'BuySell';

    return (
        <footer className={`bg-dark-900 text-gray-400 py-10 ${isDashboard ? 'mt-32 -mx-6 -mb-6' : ''}`}>
            <div className="max-w-7xl mx-auto px-6 grid sm:grid-cols-2 lg:grid-cols-4 gap-8">
                <div className="space-y-3">
                    <div className="h-10 flex items-center">
                        <img src={currentLogo} alt={companyName} className="h-full w-auto object-contain" />
                    </div>
                    <p className="text-[13px] leading-relaxed opacity-80 font-medium">AI-driven automation for modern dealerships — from first contact to final handshake.</p>
                </div>
                <div>
                    <h4 className="text-white font-bold mb-4 uppercase text-[10px] tracking-widest font-display">{isDashboard ? 'Quick Links' : 'Product'}</h4>
                    <ul className="space-y-2 text-[13px] font-medium">
                        {isDashboard ? (
                            <>
                                <li><Link to="/dashboard" className="hover:text-primary-400 transition-colors">Dashboard</Link></li>
                                <li><Link to="/leads" className="hover:text-primary-400 transition-colors">Leads</Link></li>
                                <li><Link to="/calls" className="hover:text-primary-400 transition-colors">Calls</Link></li>
                                <li><Link to="/settings" className="hover:text-primary-400 transition-colors">Settings</Link></li>
                            </>
                        ) : (
                            <>
                                <li><a href="/#features" className="hover:text-primary-400 transition-colors">Features</a></li>
                                <li><a href="/#automation" className="hover:text-primary-400 transition-colors">Automation</a></li>
                                <li><a href="/#testimonials" className="hover:text-primary-400 transition-colors">Testimonials</a></li>
                                <li><a href="/#faq" className="hover:text-primary-400 transition-colors">FAQ</a></li>
                            </>
                        )}
                    </ul>
                </div>
                <div>
                    <h4 className="text-white font-bold mb-4 uppercase text-[10px] tracking-widest font-display">Company</h4>
                    <ul className="space-y-2 text-[13px] font-medium">
                        <li><a href="#" className="hover:text-primary-400 transition-colors">About Us</a></li>
                        <li><a href="#" className="hover:text-primary-400 transition-colors">Careers</a></li>
                        <li><a href="#" className="hover:text-primary-400 transition-colors">Blog</a></li>
                        <li><a href="#" className="hover:text-primary-400 transition-colors">Contact</a></li>
                    </ul>
                </div>
                <div>
                    <h4 className="text-white font-bold mb-4 uppercase text-[10px] tracking-widest font-display">Contact</h4>
                    <div className="space-y-2 text-[13px] font-medium">
                        <p className="flex items-center"><i className="fas fa-envelope mr-3 text-primary-500 opacity-70"></i> abbasxLnc@gmail.com</p>
                        <p className="flex items-center"><i className="fas fa-phone mr-3 text-primary-500 opacity-70"></i> +1 (530) 723-8517</p>
                        <div className="flex space-x-4 mt-4">
                            <a href="#" className="text-gray-600 hover:text-white transition-all transform hover:scale-110"><i className="fab fa-twitter text-base"></i></a>
                            <a href="#" className="text-gray-600 hover:text-white transition-all transform hover:scale-110"><i className="fab fa-linkedin text-base"></i></a>
                            <a href="#" className="text-gray-600 hover:text-white transition-all transform hover:scale-110"><i className="fab fa-facebook text-base"></i></a>
                        </div>
                    </div>
                </div>
            </div>
            <div className="text-center text-[11px] text-gray-600 mt-10 pt-6 border-t border-gray-800/50 max-w-7xl mx-auto px-6">
                © {new Date().getFullYear()} <span className="font-extrabold opacity-80 text-blue-500">{companyName}</span>. All Rights Reserved. Built with ❤️ for the automotive industry.
            </div>
        </footer>
    );
};

export default Footer;
