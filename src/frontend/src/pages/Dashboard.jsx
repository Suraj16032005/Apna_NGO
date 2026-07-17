import { useState } from "react";
import API from "../services/api";

export default function Dashboard() {
    const [file, setFile] = useState(null);
    const [cases, setCases] = useState([]);
    const [loading, setLoading] = useState(false);

    const [searchTerm, setSearchTerm] = useState("");

    const [legalCategory, setLegalCategory] = useState("");
    const [filingType, setFilingType] = useState("");
    const [cityFilter, setCityFilter] = useState("");
    const [progress, setProgress] = useState(0);

    const handleUpload = async () => {
        if (!file) return;

        let progressInterval;

        try {
            setLoading(true);
            setProgress(0);

            // Simulated progress
            progressInterval = setInterval(() => {
                setProgress(prev => {

                    if (prev >= 95)
                        return 95;

                    // First few seconds
                    if (prev < 20)
                        return prev + 1;

                    // Main parsing phase
                    if (prev < 80)
                        return prev + 0.25;

                    // Final processing
                    return prev + 0.1;

                });
            }, 1000);

            const formData = new FormData();
            formData.append("file", file);

            const response = await API.post(
                "/upload",
                formData,
                {
                    headers: {
                        "Content-Type": "multipart/form-data",
                    },
                }
            );

            clearInterval(progressInterval);

            setProgress(100);

            setCases(response.data.cases);

            setTimeout(() => {
                setLoading(false);
            }, 500);

        } catch (error) {

            clearInterval(progressInterval);

            console.error(error);

            alert("Upload failed");

            setLoading(false);

            setProgress(0);
        }
    };

    // ----------------------------
    // Dynamic Cities
    // ----------------------------

    const cities = [
    ...new Set(
        cases.map(c => c.city || "Unknown")
    )
    ].sort();

    // ----------------------------
    // Filters
    // ----------------------------

    const filingTypes = [
    ...new Set(
        cases
        .map((c) => {
            if (!c.case_no) return null;

            return c.case_no.split("/")[0];
        })
        .filter(Boolean)
    ),
    ];

    const filteredCases = cases.filter((c) => {
        const matchesSearch =
        c.case_no?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        c.petitioner?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        c.respondent?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        c.advocates?.join(" ").toLowerCase().includes(searchTerm.toLowerCase());

        let matchesLegalCategory = true;

        if (legalCategory === "State") {

            matchesLegalCategory =
                c.state_case === true;

        }
        else if (legalCategory) {

            matchesLegalCategory =
                c.case_type === legalCategory;

        }

        const casePrefix =
        c.case_no?.split("/")[0];

        const matchesFilingType =
        !filingType ||
        casePrefix === filingType;

        const matchesCity =
        !cityFilter ||
        c.city === cityFilter;

        return (
        matchesSearch &&
        matchesLegalCategory &&
        matchesFilingType &&
        matchesCity
        );
    });

    // ----------------------------
    // KPIs
    // ----------------------------

    const totalCases = filteredCases.length;

    const criminalCases = filteredCases.filter(
        (c) => c.case_type === "Criminal"
    ).length;

    const originalCases = filteredCases.filter(
        (c) => c.case_type === "Original"
    ).length;

    const civilCases = filteredCases.filter(
        (c) => c.case_type === "Civil"
    ).length;

    const stateCases = filteredCases.filter(
        (c) => c.state_case === true
    ).length;

    return (
        <div className="min-h-screen bg-slate-100">
        <div className="max-w-7xl mx-auto p-6">

            {/* HEADER */}

            <div className="mb-8">
            <h1 className="text-4xl font-bold">
                Sanjivani Legal Intelligence
            </h1>

            <p className="text-gray-500 mt-2">
                Upload a Cause List PDF and analyze cases instantly
            </p>
            </div>

            {/* UPLOAD */}

            <div className="bg-white rounded-xl shadow p-6 mb-8 w-full lg:w-3/5">

                <h2 className="text-xl font-semibold mb-4">
                    Upload Cause List
                </h2>

                <input
                    id="pdfUpload"
                    type="file"
                    accept=".pdf"
                    className="hidden"
                    onChange={(e) => setFile(e.target.files[0])}
                />

                <div className="flex items-center gap-4">

                    {/* Buttons */}
                    <div className="flex gap-3 shrink-0">

                        <label
                            htmlFor="pdfUpload"
                            className="cursor-pointer bg-gray-700 text-white px-6 py-3 rounded-lg hover:bg-gray-800 text-center min-w-[150px]"
                        >
                            Choose PDF
                        </label>

                        <button
                            onClick={handleUpload}
                            disabled={!file || loading}
                            className="bg-blue-600 text-white px-6 py-3 rounded-lg hover:bg-blue-700 disabled:bg-gray-400 min-w-[150px]"
                        >
                            Parse PDF
                        </button>

                    </div>

                    {/* Progress Bar */}
                    {loading && (
                        <div className="flex-1">

                            <div className="flex justify-between text-sm mb-1">
                                <span>
                                {
                                    progress < 20
                                        ? "Uploading PDF..."
                                        : progress < 45
                                        ? "Reading document..."
                                        : progress < 75
                                        ? "Extracting cases..."
                                        : progress < 95
                                        ? "Preparing dashboard..."
                                        : "Finalizing..."
                                }
                                </span>
                                <span>{progress}%</span>
                            </div>

                            <div className="w-full bg-gray-200 rounded-full h-3">

                                <div
                                    className="bg-blue-600 h-3 rounded-full transition-all duration-300"
                                    style={{ width: `${progress}%` }}
                                />

                            </div>

                        </div>
                    )}

                </div>

                {file && (
                    <p className="text-gray-500 mt-4">
                        Selected File:
                        <span className="font-semibold ml-2">
                            {file.name}
                        </span>
                    </p>
                )}

            </div>

            {/* KPI CARDS */}

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4 mb-8">

            <div className="bg-white p-6 rounded-xl shadow">
                <h3 className="text-gray-500">
                Total Cases
                </h3>

                <p className="text-3xl font-bold">
                {totalCases}
                </p>
            </div>

            <div className="bg-white p-6 rounded-xl shadow">
                <h3 className="text-gray-500">
                Criminal Cases
                </h3>

                <p className="text-3xl font-bold text-red-600">
                {criminalCases}
                </p>
            </div>

            <div className="bg-white p-6 rounded-xl shadow">
                <h3 className="text-gray-500">
                Civil Cases
                </h3>

                <p className="text-3xl font-bold text-blue-600">
                {civilCases}
                </p>
            </div>

            <div className="bg-white p-6 rounded-xl shadow">
                <h3 className="text-gray-500">
                Original Cases
                </h3>

                <p className="text-3xl font-bold text-purple-600">
                {originalCases}
                </p>
            </div>

            <div className="bg-white p-6 rounded-xl shadow">
                <h3 className="text-gray-500">
                State Cases
                </h3>

                <p className="text-3xl font-bold text-green-600">
                {stateCases}
                </p>
            </div>

            </div>

            {/* FILTERS + SEARCH */}

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">

                {/* FILTERS */}

                <div className="bg-white rounded-xl shadow p-6">

                    <h2 className="text-xl font-semibold mb-4">
                        Filters
                    </h2>

                    <div className="grid grid-cols-3 gap-3">

                        <select
                            value={legalCategory}
                            onChange={(e) => setLegalCategory(e.target.value)}
                            className="border rounded-lg p-3 text-sm"
                        >
                            <option value="">Legal Category</option>
                            <option value="Criminal">Criminal</option>
                            <option value="Civil">Civil</option>
                            <option value="Original">Original</option>
                            <option value="State">State</option>
                        </select>

                        <select
                            value={filingType}
                            onChange={(e) => setFilingType(e.target.value)}
                            className="border rounded-lg p-3 text-sm"
                        >
                            <option value="">Filing Type</option>

                            {filingTypes.map((type) => (
                                <option key={type} value={type}>
                                    {type}
                                </option>
                            ))}
                        </select>

                        <select
                            value={cityFilter}
                            onChange={(e) => setCityFilter(e.target.value)}
                            className="border rounded-lg p-3 text-sm"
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

                {/* SEARCH */}

                <div className="bg-white rounded-xl shadow p-6">

                    <h2 className="text-xl font-semibold mb-4">
                        Search Cases
                    </h2>

                    <input
                        type="text"
                        placeholder="Search Case Number / Petitioner / Respondent / Advocates"
                        value={searchTerm}
                        onChange={(e) => setSearchTerm(e.target.value)}
                        className="w-full border rounded-lg p-3"
                    />

                </div>

            </div>

            {/* CASES */}

            <div className="space-y-6">

            {filteredCases.map((item, index) => (
                <div
                key={`${item.case_no}-${index}`}
                className="bg-white rounded-xl shadow p-6"
                >

                <div className="flex justify-between items-start mb-4">

                    <div>
                    <h2 className="text-xl font-bold">
                        {item.case_no}
                    </h2>

                    <p className="text-sm text-gray-500">
                        Page {item.page_no}
                    </p>
                    </div>

                    <span className="bg-blue-100 text-blue-700 px-3 py-1 rounded-full text-sm">
                    {item.case_type}
                    </span>

                </div>

                <p className="mb-2">
                    <span className="font-semibold">
                    Petitioner:
                    </span>{" "}
                    {item.petitioner}
                </p>

                <p className="mb-2">
                    <span className="font-semibold">
                    Respondent:
                    </span>{" "}
                    {item.respondent}
                </p>

                {item.linked_cases?.length > 0 && (
                    <div className="mb-4">

                        <h3 className="font-semibold mb-2">
                        Linked Cases
                        </h3>

                        <ul className="list-disc ml-6">

                        {item.linked_cases.map((lc, idx) => (
                            <li key={idx}>
                            {lc.case_no}
                            </li>
                        ))}

                        </ul>

                    </div>
                )}

                <div className="mb-3">
                    <span className="bg-green-100 text-green-700 px-3 py-1 rounded-full text-sm">
                        {item.city}
                    </span>
                </div>

                <p className="mb-4">
                    <span className="font-semibold">
                    Advocates:
                    </span>{" "}
                    {item.advocates?.join(", ")}
                </p>

                {item.remarks_list?.length > 0 && (
                    <div>

                    <h3 className="font-semibold mb-3">
                        Remarks
                    </h3>

                    <ol className="list-decimal ml-6 space-y-2">

                        {item.remarks_list.map(
                        (remark, index) => (
                            <li key={index}>
                                {remark.replace(/^\d+[\)\]]\s*/, "")}
                            </li>
                        )
                        )}

                    </ol>

                    </div>
                )}

                </div>
            ))}

            </div>

        </div>
        </div>
    );
    }