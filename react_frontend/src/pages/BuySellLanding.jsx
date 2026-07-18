import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../services/api';

const categories = [
    { icon: '🚗', label: 'Cars', query: 'reliable used car under $15,000' },
    { icon: '💻', label: 'Computers', query: 'MacBook or gaming laptop' },
    { icon: '📷', label: 'Cameras', query: 'mirrorless camera in excellent condition' },
    { icon: '🛋️', label: 'Furniture', query: 'modern furniture near me' },
    { icon: '🛠️', label: 'Tools', query: 'cordless power tools' },
    { icon: '🎸', label: 'Collectibles', query: 'vintage guitars and collectibles' },
];

const exampleListings = [
    {
        icon: '💻',
        title: '2025 MacBook Air M4 · 1TB',
        location: 'Danville / San Ramon, CA',
        price: '$929',
        condition: 'Like new',
        source: 'craigslist',
        image: '/listings/macbook-m4.jpg',
        url: 'https://www.craigslist.org/view/d/san-ramon-2025-macbook-air-m4-13in-1tb/2wexm1zAnVTKACDEy8wHLr',
    },
    {
        icon: '📷',
        title: 'Canon EOS RP Camera',
        location: 'Santa Rosa, CA',
        price: '$500',
        condition: 'Excellent',
        source: 'craigslist',
        image: '/listings/canon-rp.jpg',
        url: 'https://sfbay.craigslist.org/nby/ele/d/santa-rosa-canon-eos-rp-camera/7940590048.html',
    },
    {
        icon: '🛋️',
        title: 'Loveseat / Twin Bed',
        location: 'San Francisco, CA',
        price: '$120',
        condition: 'Furniture',
        source: 'craigslist',
        image: '/listings/loveseat.jpg',
        url: 'https://www.craigslist.org/view/d/san-francisco-loveseat-twin-bed/bijn2FDkeNX3fBmUnxJxrm',
    },
    {
        icon: '🪑',
        title: 'IKEA ÄSPERÖD Side Tables · Pair',
        location: 'SOMA / South Beach, SF',
        price: '$80',
        condition: 'Furniture',
        source: 'craigslist',
        image: '/listings/side-tables.jpg',
        url: 'https://www.craigslist.org/view/d/san-francisco-side-tables-end-tables/m1DVyQrifbC9n5bWzbv8Fa',
    },
    {
        icon: '🛋️',
        title: '85” Light Gray Sofa',
        location: 'San Francisco, CA',
        price: '$150',
        condition: 'Furniture',
        source: 'craigslist',
        image: '/listings/sofa.jpg',
        url: 'https://www.craigslist.org/view/d/san-francisco-85-single-sofa-in-light/dYkQ6f8UNHfoWm3WMppiFz',
    },
    {
        icon: '📷',
        title: 'Canon EOS 60D + 18–135mm',
        location: 'Oakland, CA',
        price: '$450',
        condition: 'Electronics',
        source: 'craigslist',
        image: '/listings/canon-60d.jpg',
        url: 'https://sfbay.craigslist.org/eby/ele/d/oakland-canon-eos-60d-18mp-dslr-camera/7939646444.html',
    },
    {
        icon: '🪑',
        title: 'Outdoor Table & Benches Set',
        location: 'Corte Madera, CA',
        price: '$100',
        condition: 'Good',
        source: 'craigslist',
        image: '/listings/table-benches.jpg',
        url: 'https://www.craigslist.org/view/d/corte-madera-table-benches-set/a2mZ8nSfaV6E3JJ9avwtsQ',
    },
    {
        icon: '🪑',
        title: 'Pottery Barn Storage Desk',
        location: 'Oakland–Montclair, CA',
        price: '$350',
        condition: 'Furniture',
        source: 'craigslist',
        image: '/listings/pottery-desk.jpg',
        url: 'https://www.craigslist.org/view/d/oakland-pottery-barn-storage-desk/khggMMnm1WwzNKj7oxoWVS',
    },
    {
        icon: '🪑',
        title: 'IKEA POÄNG Chair',
        location: 'Pleasanton, CA',
        price: '$50',
        condition: 'Furniture',
        source: 'craigslist',
        image: '/listings/poeng-chair.jpg',
        url: 'https://www.craigslist.org/view/d/pleasanton-ikea-poeng-chair/ju3P4VrJbnxzX1WS9n9mgm',
    },
];

const steps = [
    ['01', 'Tell Scout what you want', 'Describe the item, budget, condition, and distance in plain English.'],
    ['02', 'Compare the best listings', 'Scout sorts useful matches from the noise and keeps the original listing details.'],
    ['03', 'Let the agent make contact', 'Choose a listing and the voice agent can call the seller to ask questions and arrange a meeting.'],
];

export default function BuySellLanding() {
    const navigate = useNavigate();
    const [query, setQuery] = useState('');
    const [loginOpen, setLoginOpen] = useState(false);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');

    const search = (value = query) => {
        const clean = value.trim();
        if (!clean) return;
        sessionStorage.setItem('scout_initial_query', clean);
        navigate('/chatbot', { state: { initialQuery: clean } });
    };

    const handleLogin = async (event) => {
        event.preventDefault();
        setLoading(true);
        setError('');
        try {
            const data = await api.login(event.target.email.value, event.target.password.value);
            navigate(data.role === 'admin' ? '/admin_dashboard' : '/dashboard');
        } catch (err) {
            setError(err.message || 'Unable to sign in.');
        } finally {
            setLoading(false);
        }
    };

    return (
        <main className="min-h-screen bg-[#f6f5ef] text-[#171915] selection:bg-[#d8ff55] selection:text-black">
            <nav className="sticky top-0 z-40 border-b border-black/10 bg-[#f6f5ef]/90 backdrop-blur-xl">
                <div className="mx-auto flex h-20 max-w-[1440px] items-center justify-between px-5 sm:px-8 lg:px-12">
                    <button onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })} className="flex items-center gap-3" aria-label="Scout home">
                        <img src="/scout-logo.png" alt="" className="h-10 w-10 shrink-0 object-contain" />
                        <span className="text-xl font-black tracking-[-0.04em]">SCOUT</span>
                    </button>
                    <div className="hidden items-center gap-8 text-sm font-semibold md:flex">
                        <a href="#how-it-works" className="hover:opacity-55">How it works</a>
                        <a href="#finds" className="hover:opacity-55">Recent finds</a>
                        <a href="#safety" className="hover:opacity-55">Safety</a>
                    </div>
                    <div className="flex items-center gap-3">
                        <button onClick={() => setLoginOpen(true)} className="hidden rounded-full px-4 py-2 text-sm font-bold hover:bg-black/5 sm:block">Sign in</button>
                        <button onClick={() => navigate('/chatbot')} className="rounded-full bg-[#171915] px-5 py-3 text-sm font-bold text-white transition hover:-translate-y-0.5 hover:shadow-lg">
                            Open Scout <span aria-hidden="true">↗</span>
                        </button>
                    </div>
                </div>
            </nav>

            <section className="relative overflow-hidden border-b border-black/10">
                <div className="pointer-events-none absolute -right-24 top-10 h-72 w-72 rounded-full bg-[#d8ff55] blur-3xl opacity-50" />
                <div className="mx-auto grid max-w-[1440px] gap-12 px-5 pb-16 pt-16 sm:px-8 md:pt-24 lg:grid-cols-[1.25fr_.75fr] lg:px-12 lg:pb-24">
                    <div className="relative z-10">
                        <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-black/15 bg-white/60 px-3 py-2 text-xs font-extrabold uppercase tracking-[.16em]">
                            <span className="h-2 w-2 animate-pulse rounded-full bg-green-500" /> AI marketplace agent
                        </div>
                        <h1 className="max-w-5xl text-[clamp(3.6rem,8vw,8rem)] font-black leading-[.84] tracking-[-.075em]">
                            Find it.<br />Without the <span className="relative inline-block"><span className="relative z-10">hunt.</span><span className="absolute bottom-1 left-0 -z-0 h-[22%] w-full -rotate-1 bg-[#d8ff55]" /></span>
                        </h1>
                        <p className="mt-8 max-w-2xl text-lg leading-relaxed text-black/60 sm:text-xl">
                            Scout searches second-hand marketplaces for exactly what you want, compares the strongest listings, and can call the seller when you’re ready.
                        </p>

                        <div className="mt-10 max-w-3xl rounded-[2rem] border border-black/15 bg-white p-2 shadow-[0_24px_80px_rgba(20,24,15,.12)] sm:flex">
                            <label className="sr-only" htmlFor="marketplace-search">What are you looking for?</label>
                            <input
                                id="marketplace-search"
                                value={query}
                                onChange={(event) => setQuery(event.target.value)}
                                onKeyDown={(event) => event.key === 'Enter' && search()}
                                placeholder="Try “M2 MacBook under $700 near Oakland”"
                                className="min-w-0 flex-1 bg-transparent px-5 py-4 text-base font-semibold outline-none placeholder:text-black/35 sm:text-lg"
                            />
                            <button onClick={() => search()} disabled={!query.trim()} className="w-full rounded-[1.4rem] bg-[#d8ff55] px-7 py-4 font-black text-black transition hover:bg-[#c9f23e] disabled:cursor-not-allowed disabled:opacity-50 sm:w-auto">
                                Search everywhere →
                            </button>
                        </div>

                        <div className="mt-7 flex flex-wrap gap-2">
                            {categories.map((category) => (
                                <button key={category.label} onClick={() => search(category.query)} className="rounded-full border border-black/15 bg-white/50 px-4 py-2 text-sm font-bold transition hover:border-black hover:bg-white">
                                    <span className="mr-2">{category.icon}</span>{category.label}
                                </button>
                            ))}
                        </div>
                    </div>

                    <aside className="relative mx-auto w-full max-w-md self-center lg:mx-0 lg:ml-auto">
                        <div className="absolute -inset-5 rotate-3 rounded-[2.5rem] bg-[#d8ff55]" />
                        <div className="relative rounded-[2.25rem] border border-black bg-[#171915] p-6 text-white shadow-2xl">
                            <div className="flex items-center justify-between border-b border-white/15 pb-5">
                                <div><p className="text-xs font-bold uppercase tracking-[.18em] text-white/45">Scout activity</p><p className="mt-1 font-bold">Searching 3 sources</p></div>
                                <span className="grid h-11 w-11 place-items-center rounded-full bg-[#d8ff55] text-black">⌁</span>
                            </div>
                            <div className="space-y-3 py-6">
                                {['MacBook Air M2 or newer', 'Under $700', 'Within 30 miles', 'Good condition or better'].map((item, index) => (
                                    <div key={item} className="flex items-center gap-3 rounded-2xl bg-white/[.07] p-4">
                                        <span className="grid h-7 w-7 place-items-center rounded-full bg-[#d8ff55] text-xs font-black text-black">{index + 1}</span>
                                        <span className="font-semibold">{item}</span>
                                    </div>
                                ))}
                            </div>
                            <div className="rounded-2xl bg-white p-5 text-black">
                                <div className="flex items-start justify-between gap-4"><div><p className="text-xs font-black uppercase tracking-wider text-black/40">Best match</p><h3 className="mt-1 text-lg font-black">MacBook Air M2 · 16GB</h3></div><span className="font-black">$675</span></div>
                                <div className="mt-4 flex items-center justify-between text-xs font-bold text-black/50"><span>Like new · 8 mi</span><span className="text-green-700">94% match</span></div>
                            </div>
                        </div>
                    </aside>
                </div>
            </section>

            <section id="how-it-works" className="mx-auto max-w-[1440px] px-5 py-20 sm:px-8 lg:px-12 lg:py-28">
                <div className="mb-12 flex flex-col justify-between gap-5 md:flex-row md:items-end">
                    <div><p className="mb-3 text-xs font-black uppercase tracking-[.2em] text-black/45">From search to meeting</p><h2 className="max-w-3xl text-4xl font-black leading-none tracking-[-.05em] sm:text-6xl">Your entire marketplace errand, handled.</h2></div>
                    <p className="max-w-sm text-base leading-relaxed text-black/55">No endless tabs. No copying details between apps. You stay in control at every step.</p>
                </div>
                <div className="grid border-l border-t border-black/15 md:grid-cols-3">
                    {steps.map(([number, title, copy]) => (
                        <article key={number} className="min-h-64 border-b border-r border-black/15 bg-white/35 p-7 transition hover:bg-white sm:p-9">
                            <span className="font-mono text-sm font-bold text-black/35">{number}</span>
                            <h3 className="mt-12 text-2xl font-black tracking-[-.035em]">{title}</h3>
                            <p className="mt-4 leading-relaxed text-black/55">{copy}</p>
                        </article>
                    ))}
                </div>
            </section>

            <section id="finds" className="bg-[#171915] px-5 py-20 text-white sm:px-8 lg:px-12 lg:py-28">
                <div className="mx-auto max-w-[1440px]">
                    <div className="mb-12 flex items-end justify-between gap-4"><div><p className="mb-3 text-xs font-black uppercase tracking-[.2em] text-[#d8ff55]">Live around the Bay</p><h2 className="text-4xl font-black tracking-[-.05em] sm:text-6xl">Recent finds</h2><p className="mt-4 text-sm text-white/45">Current Craigslist examples from the San Francisco Bay Area. Availability can change quickly.</p></div><button onClick={() => navigate('/chatbot')} className="hidden border-b border-[#d8ff55] pb-1 font-bold text-[#d8ff55] sm:block">Start your search →</button></div>
                    <div className="grid gap-4 lg:grid-cols-3">
                        {exampleListings.map((listing) => (
                            <article key={listing.title} className="group rounded-[2rem] bg-[#242720] p-4 transition hover:-translate-y-1 hover:bg-[#2c3026]">
                                <div className="aspect-[4/3] overflow-hidden rounded-[1.4rem] bg-white/10">
                                    <img src={listing.image} alt={listing.title} loading="lazy" className="h-full w-full object-cover transition duration-500 group-hover:scale-105" />
                                </div>
                                <div className="p-3 pb-2 pt-6"><div className="flex justify-between gap-4"><h3 className="text-xl font-black">{listing.title}</h3><strong className="text-xl text-[#d8ff55]">{listing.price}</strong></div><p className="mt-2 text-sm text-white/45">{listing.location}</p><div className="mt-5 flex items-center justify-between border-t border-white/10 pt-4 text-xs font-bold uppercase tracking-wider text-white/55"><span>{listing.condition}</span>{listing.url ? <a href={listing.url} target="_blank" rel="noreferrer" className="text-[#d8ff55] hover:underline">View listing ↗</a> : <span>{listing.source}</span>}</div></div>
                            </article>
                        ))}
                    </div>
                </div>
            </section>

            <section id="safety" className="mx-auto grid max-w-[1440px] gap-8 px-5 py-20 sm:px-8 lg:grid-cols-2 lg:px-12 lg:py-28">
                <div className="rounded-[2.5rem] bg-[#d8ff55] p-8 sm:p-12"><span className="text-5xl">🛡️</span><h2 className="mt-10 text-4xl font-black tracking-[-.05em]">A smarter search.<br />Still your decision.</h2><p className="mt-5 max-w-xl text-lg leading-relaxed text-black/65">Scout never purchases an item for you. You review the source listing, approve seller contact, and choose where and whether to meet.</p></div>
                <div className="rounded-[2.5rem] border border-black/15 bg-white/50 p-8 sm:p-12"><p className="text-xs font-black uppercase tracking-[.2em] text-black/40">Built-in guardrails</p><ul className="mt-8 space-y-6">{['Original listing links stay attached to every result', 'Seller contact requires your explicit selection', 'Marketplace access respects source permissions', 'Meet in public and inspect before paying'].map((item) => <li key={item} className="flex gap-4 border-b border-black/10 pb-6 font-bold"><span className="text-green-700">✓</span>{item}</li>)}</ul></div>
            </section>

            <footer className="border-t border-black/10 px-5 py-10 sm:px-8 lg:px-12"><div className="mx-auto flex max-w-[1440px] flex-col gap-5 sm:flex-row sm:items-center sm:justify-between"><div className="flex items-center gap-3"><span className="grid h-9 w-9 place-items-center rounded-full bg-black font-black text-[#d8ff55]">S</span><strong>SCOUT</strong></div><p className="text-sm text-black/45">Find better second-hand deals with less work.</p><button onClick={() => setLoginOpen(true)} className="text-left text-sm font-bold hover:opacity-50">Account access →</button></div></footer>

            {loginOpen && (
                <div className="fixed inset-0 z-50 grid place-items-center bg-black/60 p-4 backdrop-blur-sm" onMouseDown={() => setLoginOpen(false)}>
                    <div className="w-full max-w-md rounded-[2rem] bg-[#f6f5ef] p-7 shadow-2xl sm:p-9" onMouseDown={(event) => event.stopPropagation()}>
                        <div className="flex items-start justify-between"><div><p className="text-xs font-black uppercase tracking-[.18em] text-black/40">Account access</p><h2 className="mt-2 text-3xl font-black tracking-[-.04em]">Welcome back.</h2></div><button onClick={() => setLoginOpen(false)} className="grid h-10 w-10 place-items-center rounded-full bg-black/5 text-xl" aria-label="Close login">×</button></div>
                        {error && <p className="mt-5 rounded-xl bg-red-100 p-3 text-sm font-bold text-red-800">{error}</p>}
                        <form onSubmit={handleLogin} className="mt-7 space-y-4">
                            <label className="block text-sm font-bold">Email<input name="email" type="email" required className="mt-2 w-full rounded-xl border border-black/15 bg-white px-4 py-3 outline-none focus:border-black" placeholder="you@example.com" /></label>
                            <label className="block text-sm font-bold">Password<input name="password" type="password" required className="mt-2 w-full rounded-xl border border-black/15 bg-white px-4 py-3 outline-none focus:border-black" placeholder="••••••••" /></label>
                            <button disabled={loading} className="w-full rounded-xl bg-black py-4 font-black text-white disabled:opacity-50">{loading ? 'Signing in…' : 'Sign in →'}</button>
                        </form>
                    </div>
                </div>
            )}
        </main>
    );
}
