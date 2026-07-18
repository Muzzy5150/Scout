import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../services/api';

export default function Header({ onMenuClick }) {
    const navigate = useNavigate();
    const [isDropdownOpen, setIsDropdownOpen] = useState(false);
    const [user] = useState(() => {
        try {
            return JSON.parse(localStorage.getItem('user')) || { name: 'Guest', role: 'Explorer' };
        } catch {
            return { name: 'Guest', role: 'Explorer' };
        }
    });
    const initials = (user.name || 'Guest').split(' ').map((part) => part[0]).join('').slice(0, 2).toUpperCase();

    return (
        <header className="z-40 flex h-20 w-full items-center justify-between border-b border-black/10 bg-[#f6f5ef]/95 px-4 backdrop-blur-xl sm:px-7">
            <div className="flex items-center gap-3">
                <button onClick={onMenuClick} className="grid h-10 w-10 place-items-center rounded-full border border-black/10 md:hidden" aria-label="Open navigation">
                    <i className="fas fa-bars text-sm" />
                </button>
                <button onClick={() => navigate('/')} className="flex items-center gap-3" aria-label="Scout home">
                    <img src="/scout-logo.png" alt="" className="h-10 w-10 shrink-0 object-contain" />
                    <div className="text-left"><p className="text-lg font-black leading-none tracking-[-.04em]">SCOUT</p><p className="mt-1 text-[9px] font-black uppercase tracking-[.16em] text-black/40">Marketplace agent</p></div>
                </button>
            </div>

            <div className="flex items-center gap-2">
                <button onClick={() => navigate('/chatbot')} className="hidden rounded-full bg-[#d8ff55] px-4 py-2.5 text-xs font-black sm:block">New search +</button>
                <div className="relative">
                    <button onClick={() => setIsDropdownOpen((open) => !open)} className="flex items-center gap-2 rounded-full border border-black/10 bg-white p-1.5 pr-3">
                        <span className="grid h-8 w-8 place-items-center rounded-full bg-[#171915] text-[10px] font-black text-white">{initials}</span>
                        <span className="hidden text-left sm:block"><span className="block max-w-32 truncate text-xs font-black">{user.name}</span><span className="block text-[9px] font-bold uppercase tracking-wider text-black/40">{user.role || 'Explorer'}</span></span>
                        <i className="fas fa-chevron-down text-[8px] text-black/35" />
                    </button>
                    {isDropdownOpen && (
                        <div className="absolute right-0 top-full mt-2 w-48 rounded-2xl border border-black/10 bg-white p-2 shadow-xl">
                            <button onClick={() => navigate('/settings')} className="w-full rounded-xl px-3 py-2.5 text-left text-sm font-bold hover:bg-black/5">Settings</button>
                            <button onClick={() => api.logout()} className="w-full rounded-xl px-3 py-2.5 text-left text-sm font-bold text-red-600 hover:bg-red-50">Sign out</button>
                        </div>
                    )}
                </div>
            </div>
        </header>
    );
}
