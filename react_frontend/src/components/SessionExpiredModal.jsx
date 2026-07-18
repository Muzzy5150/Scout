import React from 'react';

const SessionExpiredModal = ({ onGoHome }) => {
    return (
        <div className="fixed inset-0 z-50 flex items-center justify-center">
            {/* Backdrop */}
            <div className="absolute inset-0 bg-black/50 backdrop-blur-sm" />

            {/* Modal */}
            <div className="relative bg-white rounded-2xl shadow-2xl max-w-sm w-full mx-4 p-8 text-center">
                <div className="flex items-center justify-center w-16 h-16 bg-amber-100 rounded-full mx-auto mb-5">
                    <i className="fas fa-clock text-amber-500 text-2xl" />
                </div>

                <h2 className="text-xl font-extrabold text-gray-900 mb-2">Session Expired</h2>
                <p className="text-gray-500 text-sm mb-7">
                    Your session has timed out for security reasons. Please return to the home page and log in again.
                </p>

                <button
                    onClick={onGoHome}
                    className="w-full bg-gradient-to-r from-red-500 to-orange-500 hover:from-red-600 hover:to-orange-600 text-white font-semibold py-3 rounded-xl shadow-lg hover:shadow-xl transition-all transform hover:-translate-y-0.5"
                >
                    Go to Home Page
                </button>
            </div>
        </div>
    );
};

export default SessionExpiredModal;
