import React from "react";

export default function Filters({
    legalCategory,
    setLegalCategory,
    filingType,
    setFilingType,
    filingTypes,
    cityFilter,
    setCityFilter,
    cities,
    highCourtFilter,
    setHighCourtFilter,
    HIGH_COURTS,
    searchTerm,
    setSearchTerm
}) {
    return (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
            {/* Filters */}
            <div className="bg-white rounded-xl shadow p-6">
                <h2 className="text-xl font-semibold mb-4">Filters</h2>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                    <div className="flex flex-col gap-1">
                        <label className="text-xs font-semibold text-slate-500">High Court</label>
                        <select
                            value={highCourtFilter}
                            onChange={(e) => setHighCourtFilter(e.target.value)}
                            className="border rounded-lg p-2.5 text-sm bg-white focus:ring-1 focus:ring-blue-500 outline-none"
                        >
                            <option value="">All Courts</option>
                            {HIGH_COURTS.map((court) => (
                                <option key={court} value={court}>
                                    {court}
                                </option>
                            ))}
                        </select>
                    </div>

                    <div className="flex flex-col gap-1">
                        <label className="text-xs font-semibold text-slate-500">Legal Category</label>
                        <select
                            value={legalCategory}
                            onChange={(e) => setLegalCategory(e.target.value)}
                            className="border rounded-lg p-2.5 text-sm bg-white focus:ring-1 focus:ring-blue-500 outline-none"
                        >
                            <option value="">Legal Category</option>
                            <option value="Criminal">Criminal</option>
                            <option value="Civil">Civil</option>
                            <option value="Original">Original</option>
                            <option value="State">State</option>
                        </select>
                    </div>

                    <div className="flex flex-col gap-1">
                        <label className="text-xs font-semibold text-slate-500">Filing Type</label>
                        <select
                            value={filingType}
                            onChange={(e) => setFilingType(e.target.value)}
                            className="border rounded-lg p-2.5 text-sm bg-white focus:ring-1 focus:ring-blue-500 outline-none"
                        >
                            <option value="">Filing Type</option>
                            {filingTypes.map((type) => (
                                <option key={type} value={type}>
                                    {type}
                                </option>
                            ))}
                        </select>
                    </div>

                    <div className="flex flex-col gap-1">
                        <label className="text-xs font-semibold text-slate-500">City</label>
                        <select
                            value={cityFilter}
                            onChange={(e) => setCityFilter(e.target.value)}
                            className="border rounded-lg p-2.5 text-sm bg-white focus:ring-1 focus:ring-blue-500 outline-none"
                        >
                            <option value="">All Cities</option>
                            {cities.map((city) => (
                                <option key={city} value={city}>
                                    {city}
                                </option>
                            ))}
                        </select>
                    </div>
                </div>
            </div>

            {/* Search */}
            <div className="bg-white rounded-xl shadow p-6 flex flex-col justify-between">
                <h2 className="text-xl font-semibold mb-4">Search Cases</h2>
                <div className="relative mt-auto">
                    <input
                        type="text"
                        placeholder="Search Case Number / Petitioner / Respondent / Advocates"
                        value={searchTerm}
                        onChange={(e) => setSearchTerm(e.target.value)}
                        className="w-full border rounded-lg p-3 text-sm focus:ring-1 focus:ring-blue-500 outline-none"
                    />
                </div>
            </div>
        </div>
    );
}
