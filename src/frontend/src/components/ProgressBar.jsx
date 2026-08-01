import React from "react";

export default function ProgressBar({ loading, progress, progressStatus }) {
    if (!loading) return null;

    const { text, completed, total } = progressStatus;

    return (
        <div className="bg-white rounded-xl shadow p-5 mb-6">
            <h3 className="text-sm font-semibold text-gray-700 mb-2">Progress</h3>
            
            <div className="flex justify-between items-center text-sm font-semibold text-gray-700 mb-2">
                <span className="flex items-center gap-2">
                    <svg className="animate-spin h-4 w-4 text-blue-600" fill="none" viewBox="0 0 24 24">
                        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                    </svg>
                    {text}
                </span>
                <span className="text-blue-600 font-mono">{progress}%</span>
            </div>
            
            <div className="w-full bg-gray-100 rounded-full h-3 overflow-hidden border border-gray-200">
                <div
                    className="bg-blue-600 h-full rounded-full transition-all duration-300 ease-out"
                    style={{ width: `${progress}%` }}
                />
            </div>

            {total > 0 && (
                <div className="flex justify-between items-center mt-3 text-xs text-gray-500 font-medium">
                    <span>Overall progress</span>
                    <span>{completed} / {total} completed</span>
                </div>
            )}
        </div>
    );
}
