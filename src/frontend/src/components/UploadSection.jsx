import React from "react";

export default function UploadSection({
    courtFiles,
    setCourtFiles,
    onParse,
    loading,
    HIGH_COURTS
}) {
    const handleFileChange = (court, file) => {
        if (!file) return;
        if (!file.name.endsWith(".pdf")) {
            alert("Only PDF files are allowed.");
            return;
        }
        setCourtFiles(prev => ({
            ...prev,
            [court]: file
        }));
    };

    const handleRemoveFile = (court) => {
        setCourtFiles(prev => {
            const updated = { ...prev };
            delete updated[court];
            return updated;
        });
    };

    const handleClearAll = () => {
        if (window.confirm("Are you sure you want to remove all uploaded cause lists?")) {
            setCourtFiles({});
        }
    };

    const mappedCount = Object.values(courtFiles).filter(Boolean).length;

    return (
        <div className="bg-white rounded-xl shadow p-5 mb-6">
            <div className="flex justify-between items-center mb-4">
                <h2 className="text-xl font-semibold flex items-center gap-2">
                    🏛️ High Court Cause Lists
                </h2>
                {mappedCount > 0 && (
                    <button
                        onClick={handleClearAll}
                        disabled={loading}
                        className="text-xs text-red-500 hover:text-red-700 font-semibold px-2 py-1 rounded border border-red-200 hover:bg-red-50 transition-colors disabled:opacity-50"
                    >
                        Clear All Uploads
                    </button>
                )}
            </div>

            <p className="text-sm text-gray-500 mb-4">
                Upload cause list PDFs next to their respective High Court below. Only High Courts with uploaded files will be parsed.
            </p>

            {/* High Courts Table */}
            <div className="border border-gray-200 rounded-lg overflow-hidden shadow-sm mb-5 bg-white">
                <div className="max-h-[450px] overflow-y-auto">
                    <table className="min-w-full divide-y divide-gray-200">
                        <thead className="bg-gray-50 sticky top-0 z-10">
                            <tr>
                                <th className="px-6 py-3 text-left text-xs font-bold text-gray-600 uppercase tracking-wider w-1/2">
                                    High Court
                                </th>
                                <th className="px-6 py-3 text-left text-xs font-bold text-gray-600 uppercase tracking-wider w-1/2">
                                    Upload Cause List PDF
                                </th>
                            </tr>
                        </thead>
                        <tbody className="bg-white divide-y divide-gray-100">
                            {HIGH_COURTS.map(court => {
                                const file = courtFiles[court];
                                const courtId = `file-upload-${court.replace(/\s+/g, "-").toLowerCase()}`;

                                return (
                                    <tr key={court} className="hover:bg-gray-50/50 transition-colors">
                                        <td className="px-6 py-3.5 text-sm font-semibold text-gray-700">
                                            🏛️ {court} High Court
                                        </td>
                                        <td className="px-6 py-3.5">
                                            {file ? (
                                                <div className="flex items-center justify-between bg-emerald-50 border border-emerald-200 rounded-lg p-2 max-w-sm">
                                                    <div className="flex items-center gap-2 min-w-0 mr-3">
                                                        <span className="text-emerald-600 font-bold flex-shrink-0 text-base">📄</span>
                                                        <span className="text-xs font-semibold text-emerald-800 truncate" title={file.name}>
                                                            {file.name}
                                                        </span>
                                                        <span className="text-[10px] text-emerald-500 whitespace-nowrap">
                                                            ({(file.size / 1024 / 1024).toFixed(2)} MB)
                                                        </span>
                                                    </div>
                                                    <button
                                                        onClick={() => handleRemoveFile(court)}
                                                        disabled={loading}
                                                        className="text-emerald-700 hover:text-red-600 px-2 py-1 rounded transition-colors text-xs font-bold whitespace-nowrap disabled:opacity-50"
                                                    >
                                                        Remove
                                                    </button>
                                                </div>
                                            ) : (
                                                <div className="flex items-center gap-3">
                                                    <label 
                                                        htmlFor={courtId}
                                                        className={`cursor-pointer bg-gray-100 hover:bg-gray-200 text-gray-700 border border-gray-300 px-4 py-2 rounded-lg text-xs font-semibold transition-all inline-block ${
                                                            loading ? "opacity-50 cursor-not-allowed" : ""
                                                        }`}
                                                    >
                                                        Choose PDF
                                                    </label>
                                                    <input
                                                        id={courtId}
                                                        type="file"
                                                        accept=".pdf"
                                                        disabled={loading}
                                                        className="hidden"
                                                        onChange={(e) => handleFileChange(court, e.target.files[0])}
                                                    />
                                                    <span className="text-xs text-gray-400">No file selected</span>
                                                </div>
                                            )}
                                        </td>
                                    </tr>
                                );
                            })}
                        </tbody>
                    </table>
                </div>
            </div>

            {/* Parse Button */}
            <div className="flex justify-between items-center">
                <span className="text-xs font-medium text-gray-500 bg-gray-100 px-3 py-1.5 rounded-lg border">
                    {mappedCount} PDF{mappedCount !== 1 ? "s" : ""} selected for parsing
                </span>
                <button
                    onClick={onParse}
                    disabled={mappedCount === 0 || loading}
                    className="bg-blue-600 hover:bg-blue-700 text-white px-6 py-3 rounded-lg disabled:bg-gray-300 disabled:text-gray-500 transition-all font-medium min-w-[200px]"
                >
                    {loading ? "Parsing cause lists..." : `Parse Uploaded PDFs (${mappedCount})`}
                </button>
            </div>
        </div>
    );
}
