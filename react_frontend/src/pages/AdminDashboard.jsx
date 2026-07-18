import React, { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { api } from "../services/api";
import logo from "../assets/buyselllogo.png";
import Footer from "../components/Footer";

const AdminDashboard = () => {
    const [users, setUsers] = useState([]);
    const [adminProfile, setAdminProfile] = useState({
        full_name: "Loading...",
        email: "",
        role: ""
    });
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    // Modal State
    const [passwordModalOpen, setPasswordModalOpen] = useState(false);
    const [updateModalOpen, setUpdateModalOpen] = useState(false);
    const [selectedUser, setSelectedUser] = useState(null);

    // Demo Requests State
    const [demoRequests, setDemoRequests] = useState([]);
    const [demoLoading, setDemoLoading] = useState(true);
    const [demoDetailModalOpen, setDemoDetailModalOpen] = useState(false);
    const [selectedDemo, setSelectedDemo] = useState(null);
    const [demoFilter, setDemoFilter] = useState("all");

    // Fetch Initial Data
    useEffect(() => {
        const fetchData = async () => {
            try {
                setLoading(true);
                const [profile, userData] = await Promise.all([
                    api.getProfile(),
                    api.getUsers()
                ]);
                setAdminProfile(profile);
                setUsers(userData.items || []);
            } catch (err) {
                setError(err.message || "Failed to load dashboard data");
                if (err.message.includes("log in")) {
                    window.location.href = "/admin_login";
                }
            } finally {
                setLoading(false);
            }
        };
        fetchData();
    }, []);

    // Fetch Demo Requests
    useEffect(() => {
        const fetchDemos = async () => {
            try {
                setDemoLoading(true);
                const data = await api.getDemoRequests();
                setDemoRequests(data);
            } catch (err) {
                console.error("Failed to load demo requests:", err.message);
            } finally {
                setDemoLoading(false);
            }
        };
        fetchDemos();
    }, []);

    // Handlers
    const handleLogout = () => {
        api.logout();
    };

    const handleDeleteUser = async (id) => {
        if (confirm("Are you sure you want to delete this user?")) {
            try {
                await api.deleteUser(id);
                setUsers(users.filter(u => u.id !== id));
                alert("User deleted successfully!");
            } catch (err) {
                alert(err.message);
            }
        }
    };

    const handleEditUser = (user) => {
        setSelectedUser(user);
        setUpdateModalOpen(true);
    };

    const handleToggleStatus = async (id, currentStatus) => {
        try {
            await api.toggleUserStatus(id, currentStatus);
            setUsers(users.map(u => u.id === id ? { ...u, status: currentStatus === "active" ? "inactive" : "active" } : u));
        } catch (err) {
            alert(err.message);
        }
    };

    const handleCreateUser = async (e) => {
        e.preventDefault();
        const formData = new FormData(e.target);
        const userData = Object.fromEntries(formData.entries());
        try {
            const newUser = await api.createUser(userData);
            setUsers([newUser, ...users]);
            e.target.reset();
            alert("User created successfully!");
        } catch (err) {
            alert(err.message);
        }
    };

    const handleUpdateUser = async (e) => {
        e.preventDefault();
        const formData = new FormData(e.target);
        const userData = Object.fromEntries(formData.entries());
        
        // Remove password field if it's empty
        if (!userData.password || userData.password.trim() === '') {
            delete userData.password;
        }
        
        try {
            const updatedUser = await api.updateUser(selectedUser.id, userData);
            setUsers(users.map(u => u.id === selectedUser.id ? updatedUser : u));
            setUpdateModalOpen(false);
            alert("User updated successfully!");
        } catch (err) {
            alert(err.message);
        }
    };

    const handleChangePassword = async (e) => {
        e.preventDefault();
        const oldP = e.target.elements[0].value;
        const newP = e.target.elements[1].value;
        try {
            await api.changePassword(oldP, newP);
            setPasswordModalOpen(false);
            alert("Password updated successfully!");
        } catch (err) {
            alert(err.message);
        }
    };

    const handleSearch = async (e) => {
        const query = e.target.value;
        try {
            const data = await api.getUsers(query);
            setUsers(data.items || []);
        } catch (err) {
            console.error("Search failed:", err);
        }
    };

    const handleDemoStatusUpdate = async (id, status) => {
        try {
            await api.updateDemoStatus(id, status);
            setDemoRequests(prev => prev.map(d => d._id === id ? { ...d, status } : d));
            if (selectedDemo && selectedDemo._id === id) {
                setSelectedDemo(prev => ({ ...prev, status }));
            }
        } catch (err) {
            alert(err.message);
        }
    };

    if (loading) return (
        <div className="min-h-screen flex items-center justify-center bg-gray-50">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
        </div>
    );

    return (
        <div className="min-h-screen bg-gray-50 font-sans text-gray-900 overflow-x-hidden">
            {/* Header */}
            <header className="bg-white/90 backdrop-blur-xl border-b border-gray-200 sticky top-0 z-30 px-6 sm:px-8 py-4 flex justify-between items-center shadow-sm transition-all">
                <div className="flex items-center gap-6">
                    <img src={logo} className="h-10 w-auto object-contain" alt="BuySellOS" />
                    <div className="hidden sm:block h-6 w-px bg-gray-200"></div>
                    <h1 className="text-xl font-bold text-gray-800 tracking-tight hidden sm:block">Admin Console</h1>
                </div>

                <div className="flex items-center gap-6">
                    {/* Admin Profile Display */}
                    <div className="text-right hidden md:block">
                        <p className="text-sm font-bold text-gray-900 leading-none">{adminProfile.full_name}</p>
                        <p className="text-[10px] text-blue-600 font-bold uppercase tracking-wider mt-1">{adminProfile.role || 'Super Admin'}</p>
                    </div>

                    <div className="h-8 w-8 rounded-full bg-gradient-to-br from-blue-600 to-indigo-700 flex items-center justify-center text-white font-bold text-xs shadow-md md:hidden">
                        {adminProfile.full_name ? adminProfile.full_name.charAt(0) : 'A'}
                    </div>

                    <button
                        onClick={handleLogout}
                        className="group flex items-center gap-2 px-4 py-2 rounded-xl bg-red-50 text-red-600 hover:bg-red-600 hover:text-white transition-all duration-300 font-bold text-sm"
                    >
                        <span>Logout</span>
                        <i className="fas fa-sign-out-alt group-hover:translate-x-1 transition-transform"></i>
                    </button>
                </div>
            </header>

            {/* Main Content */}
            <main className="max-w-7xl mx-auto py-10 px-6 space-y-10">
                {error && (
                    <div className="bg-red-50 border-l-4 border-red-500 p-4 rounded-md">
                        <p className="text-red-700 font-medium">Error: {error}</p>
                    </div>
                )}

                {/* Admin Profile */}
                <section className="bg-white rounded-xl shadow-md p-6">
                    <div className="flex justify-between items-center mb-4 border-b pb-2">
                        <h2 className="text-xl font-semibold text-gray-900">Admin Profile</h2>
                        <button
                            onClick={() => setPasswordModalOpen(true)}
                            className="bg-gradient-to-r from-secondary-500 to-secondary-600 text-white text-sm px-3 py-2 rounded-md shadow-sm hover:opacity-95 transition"
                        >
                            Change Password
                        </button>
                    </div>
                    <div className="text-sm text-gray-700 space-y-1">
                        <p><span className="font-semibold">Name:</span> {adminProfile.full_name}</p>
                        <p><span className="font-semibold">Email:</span> {adminProfile.email}</p>
                        <p><span className="font-semibold">Role:</span> {adminProfile.role}</p>
                    </div>
                </section>

                {/* Create User */}
                <section className="bg-white rounded-xl shadow-md p-6">
                    <h2 className="text-xl font-semibold text-gray-900 mb-4 border-b pb-2">Create New User</h2>
                    <form className="grid grid-cols-1 md:grid-cols-5 gap-4" onSubmit={handleCreateUser}>
                        <input name="full_name" placeholder="Full Name" className="border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 outline-none" required />
                        <input name="email" type="email" placeholder="Email Address" className="border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 outline-none" required />
                        <input name="password" type="password" placeholder="Password" className="border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 outline-none" required />
                        <select name="region" className="border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 outline-none" required>
                            <option value="">Select Region</option>
                            <option value="San Francisco">San Francisco</option>
                            <option value="Los Angeles">Los Angeles</option>
                            <option value="Sacramento">Sacramento</option>
                        </select>
                        <button type="submit" className="bg-gradient-to-r from-secondary-500 to-secondary-600 text-white font-semibold py-2 rounded-lg shadow-md hover:opacity-95 transition">
                            Create
                        </button>
                    </form>
                </section>

                {/* Demo Requests */}
                <section className="bg-white rounded-xl shadow-md p-6">
                    <div className="flex flex-col md:flex-row md:justify-between md:items-start mb-6 gap-4">
                        <div>
                            <h2 className="text-xl font-semibold text-gray-900">Demo Requests</h2>
                            <p className="text-sm text-gray-500 mt-0.5">Incoming requests from potential clients</p>
                        </div>
                        <div className="flex flex-wrap items-center gap-2">
                            <button onClick={() => setDemoFilter("all")} className={`px-3 py-1 rounded-full text-xs font-semibold border transition ${ demoFilter === "all" ? "bg-gray-800 text-white border-gray-800" : "bg-white text-gray-600 border-gray-300 hover:border-gray-400" }`}>
                                All <span className="ml-1 opacity-75">{demoRequests.length}</span>
                            </button>
                            <button onClick={() => setDemoFilter("pending")} className={`px-3 py-1 rounded-full text-xs font-semibold border transition ${ demoFilter === "pending" ? "bg-yellow-500 text-white border-yellow-500" : "bg-yellow-50 text-yellow-700 border-yellow-200 hover:border-yellow-400" }`}>
                                Pending <span className="ml-1 opacity-75">{demoRequests.filter(d => d.status === "pending").length}</span>
                            </button>
                            <button onClick={() => setDemoFilter("contacted")} className={`px-3 py-1 rounded-full text-xs font-semibold border transition ${ demoFilter === "contacted" ? "bg-blue-600 text-white border-blue-600" : "bg-blue-50 text-blue-700 border-blue-200 hover:border-blue-400" }`}>
                                Contacted <span className="ml-1 opacity-75">{demoRequests.filter(d => d.status === "contacted").length}</span>
                            </button>
                            <button onClick={() => setDemoFilter("completed")} className={`px-3 py-1 rounded-full text-xs font-semibold border transition ${ demoFilter === "completed" ? "bg-green-600 text-white border-green-600" : "bg-green-50 text-green-700 border-green-200 hover:border-green-400" }`}>
                                Completed <span className="ml-1 opacity-75">{demoRequests.filter(d => d.status === "completed").length}</span>
                            </button>
                        </div>
                    </div>

                    {demoLoading ? (
                        <div className="flex justify-center py-12">
                            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
                        </div>
                    ) : (() => {
                        const filtered = demoFilter === "all" ? demoRequests : demoRequests.filter(d => d.status === demoFilter);
                        return (
                            <div>
                                <table className="w-full table-fixed border-collapse rounded-lg overflow-hidden text-sm">
                                    <colgroup>
                                        <col className="w-[20%]" />
                                        <col className="w-[30%]" />
                                        <col className="w-[18%]" />
                                        <col className="w-[18%]" />
                                        <col className="w-[14%]" />
                                    </colgroup>
                                    <thead>
                                        <tr className="bg-blue-600 text-white">
                                            <th className="p-3 text-left">Name</th>
                                            <th className="p-3 text-left">Email</th>
                                            <th className="p-3 text-left">Status</th>
                                            <th className="p-3 text-left">Submitted</th>
                                            <th className="p-3 text-center">Actions</th>
                                        </tr>
                                    </thead>
                                    <tbody className="divide-y divide-gray-200">
                                        {filtered.length === 0 ? (
                                            <tr>
                                                <td colSpan="5" className="p-10 text-center text-gray-500 font-medium">
                                                    {demoRequests.length === 0 ? "No demo requests yet." : `No ${demoFilter} requests.`}
                                                </td>
                                            </tr>
                                        ) : (
                                            filtered.map(demo => (
                                                <tr key={demo._id} className="hover:bg-gray-50 transition">
                                                    <td className="p-3 font-medium text-gray-900 truncate">{demo.full_name}</td>
                                                    <td className="p-3 text-gray-600 truncate">{demo.email}</td>
                                                    <td className="p-3">
                                                        <select
                                                            value={demo.status}
                                                            onChange={(e) => handleDemoStatusUpdate(demo._id, e.target.value)}
                                                            className={`text-xs font-semibold px-2 py-1 rounded cursor-pointer outline-none focus:ring-2 focus:ring-blue-300 border-0 ${
                                                                demo.status === "pending" ? "bg-yellow-100 text-yellow-700" :
                                                                demo.status === "contacted" ? "bg-blue-100 text-blue-700" :
                                                                demo.status === "completed" ? "bg-green-100 text-green-700" :
                                                                "bg-gray-100 text-gray-600"
                                                            }`}
                                                        >
                                                            <option value="pending">Pending</option>
                                                            <option value="contacted">Contacted</option>
                                                            <option value="completed">Completed</option>
                                                            <option value="cancelled">Cancelled</option>
                                                        </select>
                                                    </td>
                                                    <td className="p-3 text-gray-500 text-xs whitespace-nowrap">
                                                        {new Date(demo.created_at).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })}
                                                    </td>
                                                    <td className="p-3 text-center">
                                                        <button
                                                            onClick={() => { setSelectedDemo(demo); setDemoDetailModalOpen(true); }}
                                                            className="text-blue-600 hover:text-blue-800 font-semibold text-xs"
                                                        >
                                                            View
                                                        </button>
                                                    </td>
                                                </tr>
                                            ))
                                        )}
                                    </tbody>
                                </table>
                            </div>
                        );
                    })()}
                </section>

                {/* Manage Users */}
                <section className="bg-white rounded-xl shadow-md p-6">
                    <div className="flex flex-col md:flex-row md:justify-between md:items-center mb-6 gap-3">
                        <h2 className="text-xl font-semibold text-gray-900">Manage Users</h2>
                        <input
                            placeholder="Search users..."
                            className="border border-gray-300 rounded-lg px-4 py-2 w-full md:w-1/3 focus:ring-2 focus:ring-blue-500 outline-none"
                            onChange={handleSearch}
                        />
                    </div>

                    <div>
                        <table className="w-full table-fixed border-collapse rounded-lg overflow-hidden text-sm">
                            <colgroup>
                                <col className="w-[22%]" />
                                <col className="w-[30%]" />
                                <col className="w-[16%]" />
                                <col className="w-[14%]" />
                                <col className="w-[18%]" />
                            </colgroup>
                            <thead>
                                <tr className="bg-blue-600 text-white">
                                    <th className="p-3 text-left">Full Name</th>
                                    <th className="p-3 text-left">Email</th>
                                    <th className="p-3 text-left">Region</th>
                                    <th className="p-3 text-left">Status</th>
                                    <th className="p-3 text-center">Actions</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-gray-200">
                                {users.length === 0 ? (
                                    <tr>
                                        <td colSpan="5" className="p-10 text-center text-gray-500 font-medium">No users found.</td>
                                    </tr>
                                ) : (
                                    users.map(user => (
                                        <tr key={user.id} className="hover:bg-gray-50 transition">
                                            <td className="p-3 font-medium">{user.full_name}</td>
                                            <td className="p-3 text-gray-600">{user.email}</td>
                                            <td className="p-3">
                                                <span className="bg-blue-50 text-blue-700 px-2 py-1 rounded text-xs font-semibold">{user.region || '-'}</span>
                                            </td>
                                            <td className="p-3">
                                                <button
                                                    onClick={() => handleToggleStatus(user.id, user.status)}
                                                    className={`px-2 py-1 rounded-full text-xs font-bold transition transform active:scale-95 ${user.status === 'active' ? 'bg-green-100 text-green-700 hover:bg-green-200' : 'bg-gray-200 text-gray-600 hover:bg-gray-300'}`}
                                                >
                                                    {user.status}
                                                </button>
                                            </td>
                                            <td className="p-3 text-center space-x-3">
                                                <button
                                                    onClick={() => handleEditUser(user)}
                                                    className="text-blue-600 hover:text-blue-800 font-semibold"
                                                >
                                                    Edit
                                                </button>
                                                <button
                                                    onClick={() => handleDeleteUser(user.id)}
                                                    className="text-red-500 hover:text-red-700 font-semibold"
                                                >
                                                    Delete
                                                </button>
                                            </td>
                                        </tr>
                                    ))
                                )}
                            </tbody>
                        </table>
                    </div>
                </section>
            </main>

            {/* Modals */}

            {/* Change Password Modal */}
            {passwordModalOpen && (
                <div className="fixed inset-0 bg-black/50 flex justify-center items-center z-50 backdrop-blur-sm animate-fade-in">
                    <div className="bg-white rounded-xl p-8 shadow-2xl max-w-md w-full animate-fade-in-up">
                        <h3 className="text-lg font-semibold mb-4 text-gray-900 border-b pb-2">Change Password</h3>
                        <form className="space-y-4" onSubmit={handleChangePassword}>
                            <div>
                                <label className="block text-sm font-medium text-gray-700 mb-1">Current Password</label>
                                <input name="old_password" type="password" placeholder="Enter current password" className="w-full border p-2 rounded focus:ring-2 focus:ring-blue-500 outline-none" required />
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-700 mb-1">New Password</label>
                                <input name="new_password" type="password" placeholder="Enter new password" className="w-full border p-2 rounded focus:ring-2 focus:ring-blue-500 outline-none" required />
                            </div>
                            <div className="flex justify-end space-x-2 pt-4 border-t">
                                <button type="button" onClick={() => setPasswordModalOpen(false)} className="px-4 py-2 border rounded hover:bg-gray-50 transition">Cancel</button>
                                <button type="submit" className="bg-gradient-to-r from-secondary-500 to-secondary-600 text-white px-4 py-2 rounded font-semibold hover:opacity-95">Update Password</button>
                            </div>
                        </form>
                    </div>
                </div>
            )}

            {/* Update User Modal */}
            {updateModalOpen && selectedUser && (
                <div className="fixed inset-0 bg-black/50 flex justify-center items-center z-50 backdrop-blur-sm animate-fade-in">
                    <div className="bg-white rounded-xl p-8 shadow-2xl max-w-lg w-full animate-fade-in-up">
                        <h3 className="text-lg font-semibold mb-4 text-gray-900 border-b pb-2">View & Update User</h3>
                        <form className="space-y-4" onSubmit={handleUpdateUser}>
                            <div>
                                <label className="block text-sm font-medium text-gray-700 mb-1">Full Name</label>
                                <input name="full_name" defaultValue={selectedUser.full_name} className="w-full border p-2 rounded focus:ring-2 focus:ring-blue-500 outline-none" required />
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-700 mb-1">Email</label>
                                <input name="email" type="email" defaultValue={selectedUser.email} className="w-full border p-2 rounded focus:ring-2 focus:ring-blue-500 outline-none" required />
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-700 mb-1">New Password (optional)</label>
                                <input name="password" type="password" placeholder="Leave blank to keep current password" className="w-full border p-2 rounded focus:ring-2 focus:ring-blue-500 outline-none" />
                                <p className="text-xs text-gray-500 mt-1">Only fill this if you want to change the user's password</p>
                            </div>
                            <div className="grid grid-cols-2 gap-4">
                                <div>
                                    <label className="block text-sm font-medium text-gray-700 mb-1">Phone</label>
                                    <input name="phone" defaultValue={selectedUser.phone} className="w-full border p-2 rounded focus:ring-2 focus:ring-blue-500 outline-none" />
                                </div>
                                <div>
                                    <label className="block text-sm font-medium text-gray-700 mb-1">Address</label>
                                    <input name="address" defaultValue={selectedUser.address} className="w-full border p-2 rounded focus:ring-2 focus:ring-blue-500 outline-none" />
                                </div>
                            </div>
                            <div className="grid grid-cols-2 gap-4">
                                <div>
                                    <label className="block text-sm font-medium text-gray-700 mb-1">Region</label>
                                    <select name="region" defaultValue={selectedUser.region} className="w-full border p-2 rounded outline-none">
                                        <option value="San Francisco">San Francisco</option>
                                        <option value="Los Angeles">Los Angeles</option>
                                        <option value="Sacramento">Sacramento</option>
                                    </select>
                                </div>
                                <div>
                                    <label className="block text-sm font-medium text-gray-700 mb-1">Status</label>
                                    <select name="status" defaultValue={selectedUser.status} className="w-full border p-2 rounded outline-none">
                                        <option value="active">Active</option>
                                        <option value="inactive">Inactive</option>
                                    </select>
                                </div>
                            </div>
                            <div className="flex justify-end space-x-2 pt-4 border-t">
                                <button type="button" onClick={() => setUpdateModalOpen(false)} className="px-4 py-2 border rounded hover:bg-gray-50 transition">Cancel</button>
                                <button type="submit" className="bg-gradient-to-r from-secondary-500 to-secondary-600 text-white px-4 py-2 rounded font-semibold hover:opacity-95">Save Changes</button>
                            </div>
                        </form>
                    </div>
                </div>
            )}

            {/* Demo Request Detail Modal */}
            {demoDetailModalOpen && selectedDemo && (
                <div className="fixed inset-0 bg-black/50 flex justify-center items-center z-50 backdrop-blur-sm animate-fade-in">
                    <div className="bg-white rounded-xl p-8 shadow-2xl max-w-lg w-full animate-fade-in-up mx-4">
                        <div className="flex justify-between items-start mb-5 border-b pb-4">
                            <div>
                                <h3 className="text-lg font-semibold text-gray-900">Demo Request Details</h3>
                                <p className="text-xs text-gray-500 mt-0.5">
                                    Submitted {new Date(selectedDemo.created_at).toLocaleString("en-US", { month: "short", day: "numeric", year: "numeric", hour: "numeric", minute: "2-digit" })}
                                </p>
                            </div>
                            <span className={`text-xs font-bold px-3 py-1 rounded-full ${
                                selectedDemo.status === "pending" ? "bg-yellow-100 text-yellow-700" :
                                selectedDemo.status === "contacted" ? "bg-blue-100 text-blue-700" :
                                selectedDemo.status === "completed" ? "bg-green-100 text-green-700" :
                                "bg-gray-100 text-gray-600"
                            }`}>
                                {selectedDemo.status.charAt(0).toUpperCase() + selectedDemo.status.slice(1)}
                            </span>
                        </div>

                        <div className="space-y-3 text-sm">
                            <div className="flex gap-3">
                                <span className="font-semibold text-gray-600 w-32 shrink-0">Name</span>
                                <span className="text-gray-900">{selectedDemo.full_name}</span>
                            </div>
                            <div className="flex gap-3">
                                <span className="font-semibold text-gray-600 w-32 shrink-0">Email</span>
                                <a href={`mailto:${selectedDemo.email}`} className="text-blue-600 hover:underline break-all">{selectedDemo.email}</a>
                            </div>
                            {selectedDemo.company && (
                                <div className="flex gap-3">
                                    <span className="font-semibold text-gray-600 w-32 shrink-0">Company</span>
                                    <span className="text-gray-900">{selectedDemo.company}</span>
                                </div>
                            )}
                            {(selectedDemo.preferred_date || selectedDemo.preferred_time) && (
                                <div className="flex gap-3">
                                    <span className="font-semibold text-gray-600 w-32 shrink-0">Preferred Time</span>
                                    <span className="text-gray-900">
                                        {selectedDemo.preferred_date}{selectedDemo.preferred_time ? ` at ${selectedDemo.preferred_time}` : ""}{selectedDemo.timezone ? ` (${selectedDemo.timezone})` : ""}
                                    </span>
                                </div>
                            )}
                            {selectedDemo.message && (
                                <div className="flex gap-3">
                                    <span className="font-semibold text-gray-600 w-32 shrink-0">Message</span>
                                    <span className="text-gray-800 leading-relaxed">{selectedDemo.message}</span>
                                </div>
                            )}
                            <div className="flex gap-3 pt-2">
                                <span className="font-semibold text-gray-600 w-32 shrink-0">Update Status</span>
                                <select
                                    value={selectedDemo.status}
                                    onChange={(e) => handleDemoStatusUpdate(selectedDemo._id, e.target.value)}
                                    className={`text-xs font-semibold px-3 py-1.5 rounded cursor-pointer outline-none focus:ring-2 focus:ring-blue-300 border border-gray-200 ${
                                        selectedDemo.status === "pending" ? "bg-yellow-50 text-yellow-700" :
                                        selectedDemo.status === "contacted" ? "bg-blue-50 text-blue-700" :
                                        selectedDemo.status === "completed" ? "bg-green-50 text-green-700" :
                                        "bg-gray-50 text-gray-600"
                                    }`}
                                >
                                    <option value="pending">Pending</option>
                                    <option value="contacted">Contacted</option>
                                    <option value="completed">Completed</option>
                                    <option value="cancelled">Cancelled</option>
                                </select>
                            </div>
                        </div>

                        <div className="flex justify-end mt-6 pt-4 border-t gap-2">
                            <a
                                href={`mailto:${selectedDemo.email}?subject=Your BuySellOS Demo Request`}
                                className="flex items-center gap-2 bg-blue-600 text-white px-4 py-2 rounded-lg font-semibold text-sm hover:bg-blue-700 transition shadow-sm"
                            >
                                <i className="fas fa-envelope text-xs"></i>
                                Send Email
                            </a>
                            <button
                                type="button"
                                onClick={() => setDemoDetailModalOpen(false)}
                                className="px-4 py-2 border rounded-lg text-sm font-medium hover:bg-gray-50 transition"
                            >
                                Close
                            </button>
                        </div>
                    </div>
                </div>
            )}

            {/* Footer */}
            <Footer variant="landing" />
        </div>
    );
};

export default AdminDashboard;
