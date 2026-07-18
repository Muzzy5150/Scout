import { useNavigate, useLocation } from 'react-router-dom';

const items = [
    { name: 'Overview', path: '/dashboard', icon: 'fa-grid-2' },
    { name: 'Scout chat', path: '/chatbot', icon: 'fa-magnifying-glass' },
    { name: 'Saved leads', path: '/leads', icon: 'fa-bookmark' },
    { name: 'Agent calls', path: '/calls', icon: 'fa-phone' },
    { name: 'Parts finder', path: '/parts_search', icon: 'fa-screwdriver-wrench' },
];

export default function Sidebar({ isOpen, onClose }) {
    const navigate = useNavigate();
    const { pathname } = useLocation();
    const go = (path) => { navigate(path); onClose?.(); };

    return (
        <>
            <button aria-label="Close navigation" className={`fixed inset-0 z-[45] bg-black/50 backdrop-blur-sm transition md:hidden ${isOpen ? 'visible opacity-100' : 'invisible opacity-0'}`} onClick={onClose} />
            <aside className={`fixed inset-y-0 left-0 z-50 flex w-64 flex-col bg-[#171915] text-white transition-transform md:relative md:translate-x-0 ${isOpen ? 'translate-x-0' : '-translate-x-full'}`}>
                <div className="flex h-20 items-center justify-between border-b border-white/10 px-6 md:hidden"><strong className="tracking-tight">SCOUT</strong><button onClick={onClose} className="text-white/50">✕</button></div>
                <div className="p-5"><p className="px-3 pb-4 text-[9px] font-black uppercase tracking-[.2em] text-white/30">Workspace</p><nav className="space-y-1.5">{items.map((item) => {
                    const active = pathname === item.path;
                    return <button key={item.path} onClick={() => go(item.path)} className={`flex w-full items-center gap-3 rounded-2xl px-4 py-3 text-left text-sm font-bold transition ${active ? 'bg-[#d8ff55] text-black' : 'text-white/55 hover:bg-white/5 hover:text-white'}`}><i className={`fas ${item.icon} w-5 text-center text-xs`} />{item.name}</button>;
                })}</nav></div>
                <div className="mt-auto p-5"><div className="rounded-3xl border border-white/10 bg-white/[.05] p-5"><p className="text-[9px] font-black uppercase tracking-[.18em] text-[#d8ff55]">Scout tip</p><p className="mt-3 text-sm font-bold leading-relaxed">Include your budget, condition, and distance for stronger matches.</p><button onClick={() => go('/chatbot')} className="mt-4 text-xs font-black text-[#d8ff55]">Start a search →</button></div></div>
            </aside>
        </>
    );
}
