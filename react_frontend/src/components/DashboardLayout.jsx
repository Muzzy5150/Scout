import React, { useState } from 'react';
import Header from "./Header";
import Sidebar from "./Sidebar";

const DashboardLayout = ({ children }) => {
    const [isSidebarOpen, setIsSidebarOpen] = useState(false);

    return (
        <div className="flex h-screen flex-col overflow-hidden bg-[#f6f5ef] text-[#171915]">
            <Header onMenuClick={() => setIsSidebarOpen(true)} />
            <div className="flex flex-1 overflow-hidden relative">
                <Sidebar isOpen={isSidebarOpen} onClose={() => setIsSidebarOpen(false)} />
                <main className="relative flex-1 overflow-x-hidden overflow-y-auto p-3 md:p-5">
                    {children}
                </main>
            </div>
        </div>
    );
};

export default DashboardLayout;
