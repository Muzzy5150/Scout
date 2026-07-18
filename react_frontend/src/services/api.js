const API_BASE_URL = "/api/admin";

const getHeaders = () => {
    const token = localStorage.getItem("access_token");
    return {
        "Content-Type": "application/json",
        ...(token ? { "Authorization": `Bearer ${token}` } : {}),
    };
};

// Central fetch wrapper — intercepts 401s on authenticated requests and
// fires a 'session-expired' event so the app can show a modal.
const apiFetch = async (url, options = {}) => {
    const response = await fetch(url, options);
    if (response.status === 401 && localStorage.getItem("access_token")) {
        localStorage.removeItem("access_token");
        localStorage.removeItem("user");
        window.dispatchEvent(new CustomEvent("session-expired"));
        throw new Error("Session expired. Please log in again.");
    }
    return response;
};

export const api = {
    async login(email, password) {
        const response = await fetch(`${API_BASE_URL}/auth/login`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ email, password }),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Login failed");

        // Store session
        localStorage.setItem("access_token", data.access_token);
        localStorage.setItem("user", JSON.stringify({
            id: data.id,
            name: data.name,
            role: data.role,
            region: data.region
        }));

        return data;
    },

    logout() {
        localStorage.removeItem("access_token");
        localStorage.removeItem("user");
        window.location.href = "/";
    },

    async getProfile() {
        const response = await apiFetch(`${API_BASE_URL}/auth/me`, {
            headers: getHeaders(),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Failed to fetch profile");
        return data;
    },

    async changePassword(oldPassword, newPassword) {
        const response = await apiFetch(`${API_BASE_URL}/auth/change-password`, {
            method: "POST",
            headers: getHeaders(),
            body: JSON.stringify({ old_password: oldPassword, new_password: newPassword }),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Failed to change password");
        return data;
    },

    // User Management
    async getUsers(search = "") {
        const response = await apiFetch(`${API_BASE_URL}/users/?search=${encodeURIComponent(search)}`, {
            headers: getHeaders(),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Failed to fetch users");
        return data;
    },

    async createUser(userData) {
        const response = await apiFetch(`${API_BASE_URL}/users/`, {
            method: "POST",
            headers: getHeaders(),
            body: JSON.stringify(userData),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Failed to create user");
        return data;
    },

    async updateUser(id, userData) {
        const response = await apiFetch(`${API_BASE_URL}/users/${id}`, {
            method: "PUT",
            headers: getHeaders(),
            body: JSON.stringify(userData),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Failed to update user");
        return data;
    },

    async deleteUser(id) {
        const response = await apiFetch(`${API_BASE_URL}/users/${id}`, {
            method: "DELETE",
            headers: getHeaders(),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Failed to delete user");
        return data;
    },

    async toggleUserStatus(id, currentStatus) {
        const newStatus = currentStatus === "active" ? "inactive" : "active";
        const response = await apiFetch(`${API_BASE_URL}/users/${id}/status?new_status=${newStatus}`, {
            method: "PATCH",
            headers: getHeaders(),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Failed to update user status");
        return data;
    },

    // Dashboard & Data Isolation
    async getDashboardStats() {
        const response = await apiFetch(`${API_BASE_URL}/data/stats`, {
            headers: getHeaders(),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Failed to fetch dashboard stats");
        return data;
    },

    async getDataListings(params = {}) {
        const queryParams = new URLSearchParams();
        if (params.page) queryParams.append("page", params.page);
        if (params.limit) queryParams.append("limit", params.limit);
        if (params.search) queryParams.append("search", params.search);
        if (params.minPrice) queryParams.append("min_price", params.minPrice);
        if (params.maxPrice) queryParams.append("max_price", params.maxPrice);
        if (params.minMileage) queryParams.append("min_mileage", params.minMileage);
        if (params.maxMileage) queryParams.append("max_mileage", params.maxMileage);

        const response = await apiFetch(`${API_BASE_URL}/data/listings?${queryParams.toString()}`, {
            headers: getHeaders(),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Failed to fetch listings");
        return data;
    },

    async getListing(id) {
        const response = await apiFetch(`${API_BASE_URL}/data/listings/${id}`, {
            headers: getHeaders(),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Failed to fetch listing");
        return data;
    },

    async deployCall(id) {
        const response = await fetch(`${API_BASE_URL}/data/listings/${id}/deploy-call`, {
            method: "POST",
            headers: getHeaders(),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Failed to deploy call");
        return data;
    },

    async toggleFavorite(id) {
        const response = await apiFetch(`${API_BASE_URL}/data/listings/${id}/favorite`, {
            method: "POST",
            headers: getHeaders(),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Failed to toggle favorite");
        return data;
    },

    // Parts Search API
    async getPartsYears() {
        const response = await apiFetch(`${API_BASE_URL}/parts/years`, {
            headers: getHeaders(),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Failed to fetch parts years");
        return data;
    },

    async getPartsFormData(year = null) {
        const url = year ? `${API_BASE_URL}/parts/form-data?year=${year}` : `${API_BASE_URL}/parts/form-data`;
        const response = await apiFetch(url, {
            headers: getHeaders(),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Failed to fetch parts form data");
        return data;
    },

    async getPartsCategories() {
        const response = await apiFetch(`${API_BASE_URL}/parts/categories`, {
            headers: getHeaders(),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Failed to fetch parts categories");
        return data;
    },

    async searchParts(formData) {
        const response = await apiFetch(`${API_BASE_URL}/parts/search`, {
            method: "POST",
            headers: getHeaders(),
            body: JSON.stringify(formData),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Search failed");
        return data;
    },

    async getCalls(params = {}) {
        const queryString = new URLSearchParams(params).toString();
        const url = `${API_BASE_URL}/data/calls${queryString ? `?${queryString}` : ''}`;
        const response = await apiFetch(url, {
            headers: getHeaders(),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Failed to fetch calls");
        return data;
    },

    async getCall(id) {
        const response = await apiFetch(`${API_BASE_URL}/data/calls/${id}`, {
            headers: getHeaders(),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Failed to fetch call details");
        return data;
    },

    // Demo Request (public endpoint, no auth needed)
    async submitDemoRequest(demoData) {
        const response = await fetch("/api/demo-request", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(demoData),
        });

        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Failed to submit demo request");
        return data;
    },

    // Demo Requests (admin)
    async getDemoRequests() {
        const response = await apiFetch(`/api/demo-requests`, {
            headers: getHeaders(),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Failed to fetch demo requests");
        return data;
    },

    async updateDemoStatus(id, status) {
        const response = await apiFetch(`/api/demo-requests/${id}/status?status=${encodeURIComponent(status)}`, {
            method: "PATCH",
            headers: getHeaders(),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Failed to update demo request status");
        return data;
    },
};
